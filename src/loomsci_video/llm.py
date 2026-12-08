# -*- coding: utf-8 -*-
"""Minimal OpenAI-compatible JSON client (environment-only credentials)."""
from __future__ import annotations

import json
import os
import re
import urllib.request


def _config() -> tuple[str, str, str]:
    key = os.environ.get("OPENAI_API_KEY") or os.environ.get("DEEPSEEK_API_KEY")
    base = os.environ.get("OPENAI_BASE_URL") or os.environ.get(
        "DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
    model = os.environ.get("LOOMSCI_LLM_MODEL", "deepseek-chat")
    if not key:
        raise RuntimeError("Set OPENAI_API_KEY or DEEPSEEK_API_KEY")
    return base.rstrip("/"), key, model


def _loads(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text.strip())
        text = re.sub(r"\s*```$", "", text)
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start:end + 1])
        raise


def chat_json(prompt: str, *, system: str | None = None, timeout: int = 180,
              max_tokens: int = 6000, temperature: float = 0.55) -> dict:
    base, key, model = _config()
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    req = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8", "replace"))
    message = ((data.get("choices") or [{}])[0].get("message") or {})
    return _loads(str(message.get("content") or message.get("reasoning_content") or ""))
