"""Local-workstation AI profiles. Secrets live only in server memory or environment."""
from copy import deepcopy
import json
import math
import os
from pathlib import Path
import re
import threading
from urllib.parse import urlsplit

PROVIDERS = {
    "llama_cpp": {"label":"llama.cpp", "url":"http://127.0.0.1:8080/v1", "env":"LLAMA_CPP_API_KEY"},
    "openai": {"label":"OpenAI", "url":"https://api.openai.com/v1", "env":"OPENAI_API_KEY"},
    "claude": {"label":"Claude", "url":"https://api.anthropic.com/v1", "env":"ANTHROPIC_API_KEY"},
    "gemini": {"label":"Gemini", "url":"https://generativelanguage.googleapis.com/v1beta", "env":"GEMINI_API_KEY"},
    "ollama": {"label":"Ollama (existing)", "url":"http://127.0.0.1:11434", "env":"OLLAMA_API_KEY"},
}
CLOUD = {"openai","claude","gemini"}
_lock = threading.RLock()
_secrets = {}


def ai_directory(session):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}",session):
        raise ValueError("Invalid session")
    return Path("cache/sessions") / session / "ai"


def defaults(provider="ollama"):
    from config import get_config, get_ollama_url
    config = get_config()
    return dict(provider=provider, model=config.OLLAMA_MODEL if provider=="ollama" else "",
                base_url=get_ollama_url(config) if provider=="ollama" else PROVIDERS[provider]["url"],
                timeout=60, max_tokens=2048, share_context=True, cloud_consent=False,
                tool_mode="inspect", max_runs=1, max_rounds=8, wall_seconds=180, skills=[])


def load_settings(session,provider=None):
    with _lock:
        path = ai_directory(session)/"settings.json"
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        selected = provider or data.get("active","ollama")
        if selected not in PROVIDERS:
            raise ValueError("Unknown AI provider")
        result = defaults(selected)
        result.update(data.get("profiles",{}).get(selected,{}))
        return result


def validate_settings(settings):
    if not isinstance(settings,dict):
        raise ValueError("AI settings must be an object")
    settings = deepcopy(settings)
    provider = settings.get("provider")
    if not isinstance(provider,str) or provider not in PROVIDERS:
        raise ValueError("Choose a supported AI provider")
    model = settings.get("model") or ""
    if not isinstance(model,str):
        raise ValueError("Model identifier must be text")
    model = model.strip()
    # Local servers can advertise opaque IDs containing a Windows GGUF path.
    # This value is sent as JSON; it is never opened or executed as a path.
    valid_model = (not any(ord(char)<32 or ord(char)==127 for char in model)
                   if provider not in CLOUD else bool(re.fullmatch(r"[A-Za-z0-9_./:@+-]*",model)))
    if len(model)>150 or not valid_model:
        raise ValueError("Enter a valid model identifier")
    settings["model"] = model
    url = settings.get("base_url") or ""
    if not isinstance(url,str):
        raise ValueError("Server URL must be text")
    url = url.strip().rstrip("/")
    parsed = urlsplit(url)
    if parsed.scheme not in ("http","https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Server URL must be HTTP(S), without embedded credentials, query or fragment")
    if provider in CLOUD and url != PROVIDERS[provider]["url"]:
        raise ValueError("Cloud providers use their official API endpoints")
    settings["base_url"] = url
    for name,low,high in (("timeout",5,180),("max_tokens",128,8192),("max_runs",1,5),
                          ("max_rounds",1,12),("wall_seconds",15,600)):
        value = settings.get(name)
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or int(value)!=value or not low<=value<=high:
            raise ValueError(f"{name} must be an integer from {low} to {high}")
        settings[name] = int(value)
    if settings.get("tool_mode") not in ("off","inspect","run"):
        raise ValueError("Choose chat, inspect, or bounded run tools")
    for name in ("share_context","cloud_consent"):
        if type(settings.get(name)) is not bool:
            raise ValueError("Invalid AI permission")
    if not isinstance(settings.get("skills"),list) or len(settings["skills"])>8:
        raise ValueError("Enable at most eight skills")
    from .skills import validate_name
    for name in settings["skills"]:
        validate_name(name)
    return settings


def save_settings(session,settings,api_key="",clear_key=False):
    settings = validate_settings(settings)
    if not isinstance(api_key,str) or len(api_key)>4096 or "\n" in api_key or "\r" in api_key:
        raise ValueError("Invalid API key")
    provider = settings["provider"]
    with _lock:
        path = ai_directory(session)/"settings.json"
        path.parent.mkdir(parents=True,exist_ok=True)
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"profiles":{}}
        data["active"] = provider
        data["profiles"][provider] = settings
        # Same process serializes settings; atomic replacement protects restart reads.
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data,indent=2),encoding="utf-8")
        temporary.replace(path)
        if clear_key:
            _secrets.pop((str(path.resolve()),provider),None)
        elif api_key.strip():
            _secrets[(str(path.resolve()),provider)] = api_key.strip()
    return settings


def get_key(session,provider):
    with _lock:
        return _secrets.get((str((ai_directory(session)/"settings.json").resolve()),provider)) or os.getenv(PROVIDERS[provider]["env"],"")


def public_status(session):
    settings = load_settings(session)
    return {"provider":settings["provider"],"label":PROVIDERS[settings["provider"]]["label"],
            "model":settings["model"],"key_configured":bool(get_key(session,settings["provider"]))}
