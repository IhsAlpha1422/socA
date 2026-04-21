"""Minimal OpenRouter client (OpenAI-compatible chat completions)."""
import json
import logging
import os

import requests

log = logging.getLogger(__name__)

API_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = os.environ.get("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")
API_KEY = os.environ.get("OPENROUTER_API_KEY", "")


def chat_completion(messages, system=None, model=None, json_mode=False, temperature=0.2):
    if not API_KEY:
        log.warning("OPENROUTER_API_KEY not set — returning stub response")
        return "[stub] OpenRouter key missing, skipping LLM call."

    msgs = []
    if system:
        msgs.append({"role": "system", "content": system})
    msgs.extend(messages)

    payload = {
        "model": model or DEFAULT_MODEL,
        "messages": msgs,
        "temperature": temperature,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/soc-lab",
        "X-Title": "SOC Lab AI Analyst",
    }
    try:
        r = requests.post(API_URL, headers=headers, json=payload, timeout=60)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except requests.RequestException as e:
        log.error("openrouter call failed: %s", e)
        return ""


def chat_json(messages, system=None, model=None):
    """Force a JSON response, parse it, tolerate malformed output."""
    raw = chat_completion(messages, system=system, model=model,
                          json_mode=True, temperature=0.1)
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # some models wrap JSON in ```json ... ```
        cleaned = raw.strip().strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            log.error("could not parse LLM JSON output: %r", raw[:400])
            return {}
