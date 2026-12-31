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
        
        # Detect provider and set up
        self.provider = "gemini"
        self.api_key = ""
        
        # Check environment variables
        if os.environ.get("GEMINI_API_KEY"):
            self.provider = "gemini"
            self.api_key = os.environ.get("GEMINI_API_KEY")
            self.model_name = model_name or "gemini-2.5-flash"
            if GEMINI_AVAILABLE:
                genai.configure(api_key=self.api_key, transport='rest')
        elif os.environ.get("OPENAI_API_KEY"):
            self.provider = "openai"
            self.api_key = os.environ.get("OPENAI_API_KEY")
            self.model_name = model_name or "gpt-4o-mini"
        elif os.environ.get("ANTHROPIC_API_KEY"):
            self.provider = "anthropic"
            self.api_key = os.environ.get("ANTHROPIC_API_KEY")
            self.model_name = model_name or "claude-3-5-haiku-latest"
        else:
            self.provider = "mock"
            self.model_name = "mock-model"
            print(f"[WARNING] No API key found for {self.name}. Agent will run in MOCK mode.")

    def run(self, prompt: str, temperature: float = 0.2, retries: int = 3) -> str:
        """Run the agent with a user prompt, returning the text response."""
        for attempt in range(retries):
            try:
                # Proactively sleep 4 seconds to respect the 15 RPM free tier limit
                if self.provider != "mock":
                    time.sleep(4.0)
                    
                if self.provider == "gemini":
                    res = self._run_gemini(prompt, temperature)
                elif self.provider == "openai":
                    res = self._run_openai(prompt, temperature)
                elif self.provider == "anthropic":
                    res = self._run_anthropic(prompt, temperature)
                else:
                    res = self._run_mock(prompt)
                return res
            except Exception as e:
                print(f"  [ERROR] {self.name} failed (attempt {attempt + 1}/{retries}): {e}")
                if attempt < retries - 1:
                    # If rate limited (429), back off for 15 seconds
                    if "429" in str(e) or "Too Many Requests" in str(e):
                        print("    [RATE LIMIT] Hitting Gemini API limit. Backing off for 15 seconds...")
                        time.sleep(15)
                    else:
                        time.sleep(3 * (attempt + 1))
                else:
                    raise e
        return ""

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
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent?key={self.api_key}"
        headers = {"Content-Type": "application/json"}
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
