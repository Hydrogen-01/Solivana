import copy
import json
import os
import threading

SETTINGS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'instance',
    'settings.json',
)

_lock = threading.Lock()

DEFAULT_HELPLINES = [
    {"name": "Emergency Services", "number": "112", "tel": "112", "desc": "Immediate police, medical & ambulance"},
    {"name": "Tele-MANAS (Govt. of India)", "number": "14416", "tel": "14416", "desc": "24/7 free national mental health helpline"},
    {"name": "Vandrevala Foundation", "number": "+91 9999 666 555", "tel": "+919999666555", "desc": "24/7 free counseling & support"},
    {"name": "KIRAN Helpline (MSJE)", "number": "1800-599-0019", "tel": "18005990019", "desc": "24/7 toll-free mental health support"},
]

DEFAULT_SETTINGS = {
    "llm_provider": "auto",
    "gemini_model": "gemini-2.5-flash-lite",
    "groq_model": "llama-3.3-70b-versatile",
    "openrouter_model": "meta-llama/llama-3.3-70b-instruct:free",
    "openai_base_url": "https://api.openai.com/v1",
    "openai_model": "gpt-4o-mini",
    "api_keys": {
        "GEMINI_API_KEY": "",
        "GROQ_API_KEY": "",
        "OPENROUTER_API_KEY": "",
        "OPENAI_API_KEY": "",
    },
    "announcement": "",
    "helplines": copy.deepcopy(DEFAULT_HELPLINES),
    "metrics": {
        "total_chats": 0,
        "crisis_alerts": 0,
        "screeners_started": 0,
    },
}

LLM_ENV_KEYS = (
    "GEMINI_API_KEY",
    "GROQ_API_KEY",
    "OPENROUTER_API_KEY",
    "OPENAI_API_KEY",
)


def _read_raw():
    os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
    if not os.path.exists(SETTINGS_PATH):
        return copy.deepcopy(DEFAULT_SETTINGS)
    try:
        with open(SETTINGS_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        merged = copy.deepcopy(DEFAULT_SETTINGS)
        for k, v in data.items():
            if k in ("api_keys", "metrics") and isinstance(v, dict):
                merged[k].update(v)
            else:
                merged[k] = v
        return merged
    except Exception:
        return copy.deepcopy(DEFAULT_SETTINGS)


def _write_raw(data):
    os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
    with open(SETTINGS_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)


def load_settings():
    with _lock:
        return _read_raw()


def apply_llm_settings_to_env(settings=None):
    """Apply saved LLM provider settings & keys to os.environ for live switching."""
    if settings is None:
        settings = load_settings()

    if settings.get("llm_provider"):
        os.environ["LLM_PROVIDER"] = str(settings["llm_provider"]).strip().lower()
    if settings.get("gemini_model"):
        os.environ["GEMINI_MODEL"] = str(settings["gemini_model"]).strip()
    if settings.get("groq_model"):
        os.environ["GROQ_MODEL"] = str(settings["groq_model"]).strip()
    if settings.get("openrouter_model"):
        os.environ["OPENROUTER_MODEL"] = str(settings["openrouter_model"]).strip()
    if settings.get("openai_base_url"):
        os.environ["OPENAI_BASE_URL"] = str(settings["openai_base_url"]).strip()
    if settings.get("openai_model"):
        os.environ["OPENAI_MODEL"] = str(settings["openai_model"]).strip()

    api_keys = settings.get("api_keys", {})
    for key_name in LLM_ENV_KEYS:
        val = (api_keys.get(key_name) or "").strip()
        if val:
            os.environ[key_name] = val


def _mask_key(val):
    val = (val or "").strip()
    if not val:
        return ""
    if len(val) <= 4:
        return "••••"
    return "••••••••" + val[-4:]


def get_public_llm_settings():
    """Return LLM settings safe to show in the Admin UI (keys are masked)."""
    s = load_settings()
    api_keys = s.get("api_keys", {})
    return {
        "llm_provider": s.get("llm_provider", "auto"),
        "gemini_model": s.get("gemini_model", "gemini-2.5-flash-lite"),
        "groq_model": s.get("groq_model", "llama-3.3-70b-versatile"),
        "openrouter_model": s.get("openrouter_model", "meta-llama/llama-3.3-70b-instruct:free"),
        "openai_base_url": s.get("openai_base_url", "https://api.openai.com/v1"),
        "openai_model": s.get("openai_model", "gpt-4o-mini"),
        "keys_configured": {
            k: bool((api_keys.get(k) or os.getenv(k, "")).strip())
            for k in LLM_ENV_KEYS
        },
        "keys_masked": {
            k: _mask_key(api_keys.get(k) or os.getenv(k, ""))
            for k in LLM_ENV_KEYS
        },
    }


def update_llm_settings(payload):
    with _lock:
        s = _read_raw()
        allowed_providers = {"auto", "gemini", "groq", "openrouter", "openai", "local", "fallback"}
        provider = str(payload.get("llm_provider", s["llm_provider"])).strip().lower()
        if provider in allowed_providers:
            s["llm_provider"] = provider

        for field in ("gemini_model", "groq_model", "openrouter_model", "openai_base_url", "openai_model"):
            if field in payload and str(payload[field]).strip():
                s[field] = str(payload[field]).strip()

        # Update or clear API keys (empty string with clear flag removes it)
        clear_keys = payload.get("clear_keys", []) or []
        for key_name in LLM_ENV_KEYS:
            if key_name in clear_keys:
                s["api_keys"][key_name] = ""
                os.environ.pop(key_name, None)
            elif key_name in payload:
                new_val = str(payload[key_name] or "").strip()
                if new_val:
                    s["api_keys"][key_name] = new_val

        _write_raw(s)
    apply_llm_settings_to_env(s)
    return get_public_llm_settings()


def update_announcement(text):
    with _lock:
        s = _read_raw()
        s["announcement"] = str(text or "").strip()[:400]
        _write_raw(s)
        return s["announcement"]


def get_announcement():
    return load_settings().get("announcement", "")


def get_helplines():
    helplines = load_settings().get("helplines")
    if isinstance(helplines, list) and helplines:
        return helplines
    return copy.deepcopy(DEFAULT_HELPLINES)


def save_helplines(helplines):
    cleaned = []
    for item in helplines:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()
        number = str(item.get("number", "")).strip()
        desc = str(item.get("desc", "")).strip()
        if name and number:
            tel = "".join(ch for ch in number if ch.isdigit() or ch == "+")
            cleaned.append({
                "name": name[:80],
                "number": number[:40],
                "tel": tel or number[:40],
                "desc": desc[:140],
            })
    if not cleaned:
        return False, "At least one helpline entry is required."
    with _lock:
        s = _read_raw()
        s["helplines"] = cleaned
        _write_raw(s)
    return True, cleaned


def increment_metric(metric_name):
    if metric_name not in ("total_chats", "crisis_alerts", "screeners_started"):
        return
    with _lock:
        s = _read_raw()
        s["metrics"][metric_name] = int(s["metrics"].get(metric_name, 0)) + 1
        _write_raw(s)


def get_metrics():
    return load_settings().get("metrics", {
        "total_chats": 0,
        "crisis_alerts": 0,
        "screeners_started": 0,
    })
