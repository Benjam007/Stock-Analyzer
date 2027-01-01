import os
import sys
import time
import requests
import ssl
from typing import Dict, Any, Optional

# Disable SSL verification globally to prevent certificate verify failed errors on Windows
try:
    ssl._create_default_https_context = ssl._create_unverified_context
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except Exception:
    pass

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

class BaseAgent:
    """
    Base Agent class that manages calls to LLMs (Gemini, OpenAI, Anthropic).
    Defaults to Gemini via official SDK, falls back to direct API requests for others.
    """
    
    def __init__(self, name: str, system_prompt: str, model_name: Optional[str] = None):
        self.name = name
        self.system_prompt = system_prompt
        
        # Provider order: OpenAI first when available (Gemini model 404s
        # previously killed every stock while a valid OpenAI key sat unused),
        # then Gemini, then Anthropic. run() falls through on failure.
        self.providers = []
        if os.environ.get("OPENAI_API_KEY"):
            self.providers.append(("openai", os.environ["OPENAI_API_KEY"],
                                   os.environ.get("OPENAI_MODEL") or model_name or "gpt-4o-mini"))
        if os.environ.get("GEMINI_API_KEY"):
            self.providers.append(("gemini", os.environ["GEMINI_API_KEY"],
                                   os.environ.get("GEMINI_MODEL") or "gemini-flash-latest"))
        if os.environ.get("ANTHROPIC_API_KEY"):
            self.providers.append(("anthropic", os.environ["ANTHROPIC_API_KEY"],
                                   os.environ.get("ANTHROPIC_MODEL") or "claude-3-5-haiku-latest"))
        if self.providers:
            self.provider, self.api_key, self.model_name = self.providers[0]
            print(f"[INFO] {self.name}: provider={self.provider} model={self.model_name} "
                  f"fallbacks={[p[0] for p in self.providers[1:]]}")
        else:
            self.provider, self.api_key, self.model_name = "mock", "", "mock-model"
            print(f"[WARNING] No API key found for {self.name}. Agent will run in MOCK mode.")

    def run(self, prompt: str, temperature: float = 0.2, retries: int = 3) -> str:
        """Run with provider fallback: a failing/invalid-model provider
        (e.g. Gemini 404) falls through to the next configured provider."""
        if self.provider == "mock":
            if os.environ.get("ALLOW_MOCK_ANALYSIS") == "1":
                return self._run_mock(prompt)
            raise RuntimeError(
                f"{self.name}: no LLM API key configured; refusing mock analysis "
                "(set OPENAI_API_KEY/GEMINI_API_KEY, or ALLOW_MOCK_ANALYSIS=1 locally)")
        errors = []
        for provider, api_key, model_name in self.providers:
            self.provider, self.api_key, self.model_name = provider, api_key, model_name
            for attempt in range(retries):
                try:
                    if provider == "gemini":
                        time.sleep(4.0)  # respect Gemini free-tier RPM
                        return self._run_gemini(prompt, temperature)
                    if provider == "openai":
                        return self._run_openai(prompt, temperature)
                    return self._run_anthropic(prompt, temperature)
                except Exception as e:
                    errors.append(f"{provider}/{model_name}: {e}")
                    print(f"  [ERROR] {self.name} {provider} attempt {attempt + 1}/{retries}: {e}")
                    # Invalid model / auth / not-found will not heal on retry:
                    # fall through to the next provider immediately.
                    if any(code in str(e) for code in ("404", "401", "403", "400")):
                        break
                    if attempt < retries - 1:
                        time.sleep(15 if "429" in str(e) else 3 * (attempt + 1))
            print(f"  [FALLBACK] {self.name}: {provider} exhausted, trying next provider")
        raise RuntimeError(f"{self.name}: all LLM providers failed: " + " | ".join(errors))

    def _run_gemini(self, prompt: str, temperature: float) -> str:
        """Call Gemini API using Google Generative AI SDK."""
        return self._run_gemini_http(prompt, temperature)
        
        model = genai.GenerativeModel(
            model_name=self.model_name,
            generation_config=generation_config,
            system_instruction=self.system_prompt
        )
        
        response = model.generate_content(prompt)
        return response.text

    def _run_gemini_http(self, prompt: str, temperature: float) -> str:
        """Fallback HTTP request for Gemini API."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent"
        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
        payload = {
            "contents": [
                {"role": "user", "parts": [{"text": prompt}]}
            ],
            "systemInstruction": {
                "parts": [{"text": self.system_prompt}]
            },
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": 8192
            }
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=30, verify=False)
        response.raise_for_status()
        res_json = response.json()
        return res_json["candidates"][0]["content"]["parts"][0]["text"]

    def _run_openai(self, prompt: str, temperature: float) -> str:
        """Call OpenAI API via direct HTTP request."""
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": prompt}
            ],
            "temperature": temperature,
            "max_tokens": 4096
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=30, verify=False)
        response.raise_for_status()
        res_json = response.json()
        return res_json["choices"][0]["message"]["content"]

    def _run_anthropic(self, prompt: str, temperature: float) -> str:
        """Call Anthropic API via direct HTTP request."""
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "content-type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01"
        }
        payload = {
            "model": self.model_name,
            "system": self.system_prompt,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": temperature,
            "max_tokens": 4096
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=30, verify=False)
        response.raise_for_status()
        res_json = response.json()
        return res_json["content"][0]["text"]

    def _run_mock(self, prompt: str) -> str:
        """Return a structured mock response for development/testing when no key is set."""
        return f"""### {self.name} (MOCK MODE)
[No API Key provided. This is a simulated analysis response for test purposes.]

Prompt analyzed:
"{prompt[:100]}..."

Key highlights:
- Technical signals indicate a solid buy structure.
- Sentiment signals moderate interest.
"""
