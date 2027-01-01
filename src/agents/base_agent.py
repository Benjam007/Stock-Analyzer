import os
import sys
import time
import requests
import ssl
import re
from typing import Dict, Any, Optional
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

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


class ProviderRateLimitError(RuntimeError):
    """All configured LLM providers are rate-limited/unavailable (429/503)."""
    def __init__(self, message, retry_after=None):
        super().__init__(message); self.retry_after = retry_after

def _status_code(exc):
    return getattr(getattr(exc, "response", None), "status_code", None)

def _retry_after_seconds(exc):
    resp = getattr(exc, "response", None); raw = None
    if resp is not None:
        try: raw = resp.headers.get("Retry-After")
        except Exception: raw = None
    if not raw:
        m = re.search(r"retry[- ]after[^0-9]*([0-9]+)", str(exc), re.I)
        return int(m.group(1)) if m else None
    try: return max(0, int(float(raw)))
    except Exception: pass
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
        return max(0, int((dt - datetime.now(timezone.utc)).total_seconds()))
    except Exception: return None

class BaseAgent:
    _exhausted_until = {}  # provider -> epoch; shared across agents/stocks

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

    def run(self, prompt: str, temperature: float = 0.2, retries: int = 2) -> str:
        """Fallback with 429/503 circuit breaker: no same-provider retry,
        Retry-After honoured via process-wide cooldown (default 15m/5m),
        all-providers-limited raises ProviderRateLimitError immediately."""
        if self.provider == "mock":
            if os.environ.get("ALLOW_MOCK_ANALYSIS") == "1":
                return self._run_mock(prompt)
            raise RuntimeError(f"{self.name}: no LLM API key configured; refusing mock analysis")
        errors=[]; rate_limited=[]
        for provider, api_key, model_name in self.providers:
            until=BaseAgent._exhausted_until.get(provider,0)
            if until>time.time():
                rate_limited.append(provider); errors.append(f"{provider}: circuit open {int(until-time.time())}s"); continue
            self.provider,self.api_key,self.model_name=provider,api_key,model_name
            for attempt in range(max(1,retries)):
                try:
                    if provider=="gemini": return self._run_gemini(prompt,temperature)
                    if provider=="openai": return self._run_openai(prompt,temperature)
                    return self._run_anthropic(prompt,temperature)
                except Exception as e:
                    code=_status_code(e); errors.append(f"{provider}/{model_name}: {e}")
                    print(f"  [ERROR] {self.name} {provider} attempt {attempt+1}/{retries}: {e}")
                    if code in (429,503) or "429" in str(e) or "503" in str(e):
                        wait=_retry_after_seconds(e)
                        cooldown=wait if wait is not None else (900 if code==429 or "429" in str(e) else 300)
                        BaseAgent._exhausted_until[provider]=time.time()+min(max(cooldown,60),3600)
                        rate_limited.append(provider)
                        print(f"  [RATE-LIMIT] {provider} exhausted; honouring cooldown {cooldown}s, no retry")
                        break
                    if code in (400,401,403,404): break
                    if attempt<retries-1: time.sleep(2*(attempt+1))
        if rate_limited and len(rate_limited)>=len(self.providers):
            raise ProviderRateLimitError(f"{self.name}: all LLM providers rate-limited/unavailable ({', '.join(rate_limited)}); failing fast. "+" | ".join(errors))
        raise RuntimeError(f"{self.name}: all LLM providers failed: "+" | ".join(errors))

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
        
        response = requests.post(url, headers=headers, json=payload, timeout=20, verify=False)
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
        
        response = requests.post(url, headers=headers, json=payload, timeout=20, verify=False)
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
        
        response = requests.post(url, headers=headers, json=payload, timeout=20, verify=False)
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
