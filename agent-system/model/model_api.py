# -*- coding: utf-8 -*-
"""Model API adapters for Vibe Houdini."""

from __future__ import annotations

import json
import socket
import ssl
import time
from typing import Any, Callable
from urllib import error, parse, request


def post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: float = 120.0) -> dict[str, Any]:
    raw = json.dumps(payload).encode("utf-8")
    req = request.Request(
        url,
        data=raw,
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    last_exc: Exception | None = None
    for attempt in range(1, 4):
        try:
            with request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            try:
                obj = json.loads(body)
                detail = obj.get("error", {}).get("message") or obj.get("message") or body
            except Exception:
                detail = body or str(exc)
            raise RuntimeError(f"{exc.code} {exc.reason} from {url}: {detail}") from exc
        except (error.URLError, TimeoutError, ssl.SSLError, socket.timeout, ConnectionError) as exc:
            last_exc = exc
            if attempt >= 3:
                break
            time.sleep(1.5 * attempt)
    raise RuntimeError(f"Network error from {url} after 3 attempts: {last_exc}") from last_exc


def normalize_openai_url(api_url: str) -> str:
    url = api_url.strip()
    if not url:
        return "https://api.openai.com/v1/chat/completions"
    clean = url.rstrip("/")
    if clean.endswith(("/completions", "/messages", "/generate")):
        return clean
    if clean.endswith("/v1"):
        return clean + "/chat/completions"
    if clean.endswith("/api"):
        return clean + "/v1/chat/completions"
    if clean in ("https://api.openai.com", "http://api.openai.com"):
        return clean + "/v1/chat/completions"
    return clean


def normalize_anthropic_url(api_url: str) -> str:
    url = api_url.strip() or "https://api.anthropic.com"
    clean = url.rstrip("/")
    if clean.endswith("/messages"):
        return clean
    if clean.endswith("/api"):
        return clean + "/v1/messages"
    if clean.endswith("/v1"):
        return clean + "/messages"
    return clean + "/v1/messages"


def chat_anthropic(messages: list[dict[str, Any]], model: str, base_url: str, api_key: str, timeout: float) -> dict[str, Any]:
    system_parts: list[str] = []
    converted: list[dict[str, str]] = []
    for msg in messages:
        role = msg.get("role")
        content = str(msg.get("content") or "")
        if role == "system":
            system_parts.append(content)
        elif role in ("user", "assistant"):
            converted.append({"role": role, "content": content})

    payload: dict[str, Any] = {
        "model": model,
        "messages": converted,
        "max_tokens": 4096,
        "temperature": 0.2,
    }
    if system_parts:
        payload["system"] = "\n\n".join(system_parts)

    headers = {
        "anthropic-version": "2023-06-01",
        "x-api-key": api_key,
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    obj = post_json(normalize_anthropic_url(base_url), payload, headers, timeout)
    parts = obj.get("content") or []
    text = "".join(part.get("text", "") for part in parts if isinstance(part, dict))
    return {"ok": True, "content": text}


def chat_gemini(messages: list[dict[str, Any]], model: str, base_url: str, api_key: str, timeout: float) -> dict[str, Any]:
    system_parts: list[str] = []
    contents: list[dict[str, Any]] = []
    for msg in messages:
        role = msg.get("role")
        content = str(msg.get("content") or "")
        if role == "system":
            system_parts.append(content)
            continue
        gemini_role = "model" if role == "assistant" else "user"
        contents.append({"role": gemini_role, "parts": [{"text": content}]})
    if system_parts:
        contents.insert(0, {"role": "user", "parts": [{"text": "\n\n".join(system_parts)}]})

    if base_url.strip():
        url = base_url.strip().rstrip("/")
        if "{model}" in url:
            url = url.replace("{model}", parse.quote(model))
        elif not url.endswith(":generateContent"):
            url = url + f"/v1beta/models/{parse.quote(model)}:generateContent"
    else:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{parse.quote(model)}:generateContent"
    if api_key and "key=" not in url:
        separator = "&" if "?" in url else "?"
        url = f"{url}{separator}key={parse.quote(api_key)}"

    obj = post_json(url, {"contents": contents, "generationConfig": {"temperature": 0.2}}, {}, timeout)
    candidates = obj.get("candidates") or []
    content = candidates[0].get("content", {}) if candidates else {}
    parts = content.get("parts") or []
    text = "".join(part.get("text", "") for part in parts if isinstance(part, dict))
    return {"ok": True, "content": text}


def chat_openai_compatible(
    messages: list[dict[str, Any]], model: str, base_url: str, api_key: str, timeout: float
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
    }
    if not model.lower().startswith("gpt-5"):
        payload["temperature"] = 0.2

    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    obj = post_json(normalize_openai_url(base_url), payload, headers, timeout)
    choice = (obj.get("choices") or [{}])[0]
    message = choice.get("message") or {}
    return {"ok": True, "content": message.get("content") or ""}


def stream_openai_compatible(
    messages: list[dict[str, Any]],
    model: str,
    base_url: str,
    api_key: str,
    timeout: float,
    on_delta: Callable[[str], None],
) -> str:
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "stream": True,
    }
    if not model.lower().startswith("gpt-5"):
        payload["temperature"] = 0.2

    headers = {"Accept": "text/event-stream"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    raw = json.dumps(payload).encode("utf-8")
    req = request.Request(
        normalize_openai_url(base_url),
        data=raw,
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    full: list[str] = []
    with request.urlopen(req, timeout=timeout) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                obj = json.loads(data)
            except Exception:
                continue
            choice = (obj.get("choices") or [{}])[0]
            delta = choice.get("delta") or {}
            chunk = delta.get("content") or ""
            if not chunk:
                continue
            full.append(chunk)
            on_delta(chunk)
    return "".join(full)
