import os
import sys
import time
import requests
import ssl
import re
import json
import hashlib
from typing import Dict, Any, Optional
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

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

# --- Free-tier provider rotation + budget (Equity Lens) ---
# One primary provider per day (rotated), others are fallback ONLY on
# 429/503/auth/model errors. Deterministic metrics run first in the
# orchestrator; the LLM is called once per stock for synthesis.
PROVIDER_SPECS = {
    # name: (key env vars, model env, default model, OpenAI-compatible base or None)
    "groq": (("GROQ_API_KEY",), "GROQ_MODEL", "openai/gpt-oss-120b", "https://api.groq.com/openai/v1"),
    "openrouter": (("OPENROUTER_API_KEY",), "OPENROUTER_MODEL", "openrouter/free", "https://openrouter.ai/api/v1"),
    "gemini": (("GEMINI_API_KEY",), "GEMINI_MODEL", "gemini-flash-latest", None),
    "openai": (("OPENAI_API_KEY",), "OPENAI_MODEL", "gpt-4o-mini", "https://api.openai.com/v1"),
    "cloudflare": (("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID"), "CLOUDFLARE_MODEL",
                   "@cf/meta/llama-3.3-70b-instruct-fp8-fast", "cloudflare"),
    "anthropic": (("ANTHROPIC_API_KEY",), "ANTHROPIC_MODEL", "claude-3-5-haiku-latest", None),
}
DEFAULT_ORDER = "groq,openrouter,gemini,openai,cloudflare,anthropic"
# Model fallbacks tried in order when a model 404s (retired/renamed free
# models are common). Override per provider with <PROVIDER>_MODEL_FALLBACKS
# (comma-separated). A 404 marks that model dead for the whole process and
# refunds the budget charge, so retired models cannot burn daily quota
# stock after stock.
MODEL_FALLBACKS = {
    "groq": ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"],
    "openrouter": ["openrouter/free", "google/gemma-4-31b-it:free",
                   "nvidia/nemotron-3-ultra-550b-a55b:free", "z-ai/glm-5.3:free"],
    "gemini": ["gemini-flash-latest"],
    "openai": ["gpt-4o-mini"],
    "cloudflare": ["@cf/openai/gpt-oss-120b"],
    "anthropic": ["claude-3-5-haiku-latest"],
}

def model_candidates(provider, primary):
    env = os.environ.get(provider.upper() + "_MODEL_FALLBACKS", "")
    extra = [x.strip() for x in env.split(",") if x.strip()] or MODEL_FALLBACKS.get(provider, [])
    out = []
    for m in [primary] + extra:
        if m and m not in out: out.append(m)
    return out

def configured_providers(model_name=None):
    order = [x.strip().lower() for x in os.environ.get("LLM_PROVIDER_ORDER", DEFAULT_ORDER).split(",") if x.strip()]
    out = []
    for name in order:
        spec = PROVIDER_SPECS.get(name)
        if not spec: continue
        key_envs, model_env, default_model, base = spec
        if all(os.environ.get(k) for k in key_envs):
            model = os.environ.get(model_env) or (model_name if name == "openai" else None) or default_model
            out.append((name, os.environ[key_envs[0]], model))
    # Daily rotation: primary changes by day so free quotas are spread;
    # LLM_PRIMARY_PROVIDER pins one; LLM_ROTATION=none keeps fixed order.
    primary = os.environ.get("LLM_PRIMARY_PROVIDER", "").strip().lower()
    if primary and any(p[0] == primary for p in out):
        out.sort(key=lambda p: p[0] != primary)
    elif os.environ.get("LLM_ROTATION", "daily").lower() == "daily" and len(out) > 1:
        shift = datetime.now(timezone.utc).timetuple().tm_yday % len(out)
        out = out[shift:] + out[:shift]
    return out

class _Budget:
    """Per-day/run call cap + prompt cache, persisted to LLM_CACHE_PATH.
    In GitHub Actions the file only persists if the workflow caches it;
    within a run it still dedupes identical prompts and caps calls."""
    _run_calls = 0
    @staticmethod
    def _path(): return os.environ.get("LLM_CACHE_PATH", ".cache/llm_cache.json")
    @classmethod
    def _load(cls):
        try: return json.load(open(cls._path(), encoding="utf-8"))
        except Exception: return {"days": {}, "cache": {}}
    @classmethod
    def _save(cls, data):
        try:
            os.makedirs(os.path.dirname(cls._path()) or ".", exist_ok=True)
            json.dump(data, open(cls._path(), "w", encoding="utf-8"))
        except Exception: pass
    @classmethod
    def key(cls, system, prompt):
        return hashlib.sha256((system + "\0" + prompt).encode()).hexdigest()
    @classmethod
    def cached(cls, system, prompt):
        ttl = float(os.environ.get("LLM_CACHE_TTL_HOURS", "20")) * 3600
        hit = cls._load().get("cache", {}).get(cls.key(system, prompt))
        if hit and time.time() - hit.get("ts", 0) < ttl: return hit.get("text")
        return None
    @classmethod
    def store(cls, system, prompt, text):
        data = cls._load(); data.setdefault("cache", {})[cls.key(system, prompt)] = {"ts": time.time(), "text": text}
        cls._save(data)
    @classmethod
    def charge(cls):
        """Count one HTTP attempt; raise ProviderRateLimitError at cap."""
        daily_cap = int(os.environ.get("LLM_DAILY_CALL_BUDGET", "20"))
        run_cap = int(os.environ.get("LLM_RUN_CALL_BUDGET", str(daily_cap)))
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        data = cls._load(); used = data.setdefault("days", {}).get(today, 0)
        if used >= daily_cap or cls._run_calls >= run_cap:
            raise ProviderRateLimitError(
                f"LLM budget cap reached (today {used}/{daily_cap}, run {cls._run_calls}/{run_cap}); "
                "failing fast, raise LLM_DAILY_CALL_BUDGET to spend more free quota")
        data["days"][today] = used + 1; cls._run_calls += 1; cls._save(data)
    @classmethod
    def refund(cls):
        """Give back one charge (e.g. 404 retired model: no quota consumed)."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        data = cls._load(); used = data.setdefault("days", {}).get(today, 0)
        if used > 0: data["days"][today] = used - 1
        if cls._run_calls > 0: cls._run_calls -= 1
        cls._save(data)


class BaseAgent:
    _exhausted_until = {}  # provider -> epoch; shared across agents/stocks
    _dead_models = set()   # (provider, model) that 404'd; never retried

    """
    Base Agent class that manages calls to LLMs (Gemini, OpenAI, Anthropic).
    Defaults to Gemini via official SDK, falls back to direct API requests for others.
    """
    
    def __init__(self, name: str, system_prompt: str, model_name: Optional[str] = None):
        self.name = name
        self.system_prompt = system_prompt
        
        self.providers = configured_providers(model_name)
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
        hit=_Budget.cached(self.system_prompt,prompt)
        if hit is not None:
            print(f"  [CACHE] {self.name}: cached synthesis, 0 LLM calls"); return hit
        errors=[]; rate_limited=[]
        for provider, api_key, model_name in self.providers:
            until=BaseAgent._exhausted_until.get(provider,0)
            if until>time.time():
                rate_limited.append(provider); errors.append(f"{provider}: circuit open {int(until-time.time())}s"); continue
            self.provider,self.api_key=provider,api_key
            candidates=[m for m in model_candidates(provider,model_name)
                        if (provider,m) not in BaseAgent._dead_models]
            if not candidates:
                rate_limited.append(provider); errors.append(f"{provider}: all models dead (404)"); continue
            provider_done=False
            for model_name in candidates:
             if provider_done: break
             self.model_name=model_name
             for attempt in range(max(1,retries)):
                try:
                    _Budget.charge()
                    if provider=="gemini": text=self._run_gemini(prompt,temperature)
                    elif provider=="anthropic": text=self._run_anthropic(prompt,temperature)
                    else: text=self._run_openai_compatible(provider,prompt,temperature)
                    _Budget.store(self.system_prompt,prompt,text); return text
                except ProviderRateLimitError:
                    raise
                except Exception as e:
                    code=_status_code(e); errors.append(f"{provider}/{model_name}: {e}")
                    print(f"  [ERROR] {self.name} {provider} attempt {attempt+1}/{retries}: {e}")
                    if code in (429,503) or "429" in str(e) or "503" in str(e):
                        wait=_retry_after_seconds(e)
                        cooldown=wait if wait is not None else (900 if code==429 or "429" in str(e) else 300)
                        BaseAgent._exhausted_until[provider]=time.time()+min(max(cooldown,60),3600)
                        rate_limited.append(provider); provider_done=True
                        print(f"  [RATE-LIMIT] {provider} exhausted; honouring cooldown {cooldown}s, no retry")
                        break
                    if code==404 or "404" in str(e):
                        # Retired/renamed model: kill it process-wide, refund
                        # budget, try next fallback model immediately.
                        BaseAgent._dead_models.add((provider,model_name)); _Budget.refund()
                        print(f"  [MODEL-404] {provider}/{model_name} dead; trying fallback model, budget refunded")
                        break
                    if code in (400,401,403):
                        # Bad request/auth: other models will fail too; open
                        # circuit so later stocks do not burn budget.
                        BaseAgent._exhausted_until[provider]=time.time()+3600
                        rate_limited.append(provider); provider_done=True; break
                    if attempt<retries-1: time.sleep(2*(attempt+1))
        # Providers whose every model 404'd: circuit-open them so the next
        # stock fails fast with zero calls instead of re-probing dead models.
        for provider,_,model_name in self.providers:
            if all((provider,m) in BaseAgent._dead_models for m in model_candidates(provider,model_name)):
                BaseAgent._exhausted_until[provider]=time.time()+3600
                if provider not in rate_limited: rate_limited.append(provider)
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
                "maxOutputTokens": int(os.environ.get("LLM_MAX_TOKENS","1800"))
            }
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=20, verify=True)
        response.raise_for_status()
        res_json = response.json()
        parts = (((res_json.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
        text = "".join(p.get("text","") for p in parts if isinstance(p,dict))
        if not text.strip(): raise RuntimeError("gemini: empty content in response")
        return text

    def _run_openai_compatible(self, provider, prompt, temperature):
        """OpenAI, Groq, OpenRouter (:free models) and Cloudflare Workers AI
        all speak POST /chat/completions with a Bearer key."""
        base = PROVIDER_SPECS[provider][3]
        if provider == "cloudflare":
            base = f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CLOUDFLARE_ACCOUNT_ID']}/ai/v1"
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"}
        if provider == "openrouter":
            headers["HTTP-Referer"] = os.environ.get("OPENROUTER_HTTP_REFERER", "https://benjam007.github.io/Stock-Analyzer/")
            headers["X-Title"] = "Equity Lens"
        payload = {"model": self.model_name,
                   "messages": [{"role": "system", "content": self.system_prompt},
                                {"role": "user", "content": prompt}],
                   "temperature": temperature,
                   "max_tokens": int(os.environ.get("LLM_MAX_TOKENS", "1800"))}
        response = requests.post(f"{base}/chat/completions", headers=headers, json=payload, timeout=30, verify=True)
        response.raise_for_status()
        msg = (response.json().get("choices") or [{}])[0].get("message") or {}
        text = msg.get("content") or msg.get("reasoning_content") or msg.get("reasoning")
        if not text or not str(text).strip():
            # Free reasoning models can return null content; treat as a
            # provider failure so fallback runs instead of crashing the
            # metadata parser with NoneType errors downstream.
            raise RuntimeError(f"{provider}/{self.model_name}: empty/null content in response")
        return str(text)

    def _run_openai(self, prompt, temperature):
        return self._run_openai_compatible("openai", prompt, temperature)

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
            "max_tokens": int(os.environ.get("LLM_MAX_TOKENS","1800"))
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=20, verify=True)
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
