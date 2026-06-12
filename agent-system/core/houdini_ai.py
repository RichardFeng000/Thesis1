# -*- coding: utf-8 -*-
"""AI workflows for Vibe Houdini."""

from __future__ import annotations

import re
import threading
from typing import Any, Callable

from houdini_agent.utils.ai_client import AIClient

from . import model_api, prompts


class VibeHoudiniAlgorithm:
    """Owns model calls, prompt assembly, and AI output repair strategies."""

    def __init__(self, timeout: float = 300) -> None:
        self.timeout = timeout
        self._ai_client = AIClient()
        self._chat_lock = threading.RLock()

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        provider, model, base_url, api_key = self._profile(payload)
        try:
            request_messages = prompts.build_chat_messages(payload)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}

        return self._chat_with_profile(provider, model, base_url, api_key, request_messages)

    def stream_chat(self, payload: dict[str, Any], on_delta: Callable[[str], None]) -> str:
        provider, model, base_url, api_key = self._profile(payload)
        request_messages = prompts.build_chat_messages(payload)
        if provider in ("openai", "openai_compatible") or base_url or api_key:
            return model_api.stream_openai_compatible(
                request_messages, model, base_url, api_key, self.timeout, on_delta
            )

        data = self.chat(payload)
        content = str(data.get("content") or "")
        if content:
            on_delta(content)
        return content

    def fix_houdini_python(self, payload: dict[str, Any]) -> dict[str, Any]:
        provider, model, base_url, api_key = self._profile(payload)
        code = str(payload.get("code") or "")
        error_text = str(payload.get("error") or "")
        bridge_status = payload.get("bridge_status") or {}

        messages = prompts.build_fix_messages(code, error_text, bridge_status)
        result = self._chat_with_profile(provider, model, base_url, api_key, messages)
        fixed_code = extract_python_code(str(result.get("content") or ""))

        if fixed_code and has_silent_exception(fixed_code):
            messages = messages + prompts.build_silent_exception_retry_messages(fixed_code)
            result = self._chat_with_profile(provider, model, base_url, api_key, messages)
            fixed_code = extract_python_code(str(result.get("content") or ""))

        return {"ok": bool(fixed_code), "content": fixed_code}

    def rewrite_houdini_to_nodes(self, payload: dict[str, Any]) -> dict[str, Any]:
        provider, model, base_url, api_key = self._profile(payload)
        code = str(payload.get("code") or "")
        bridge_status = payload.get("bridge_status") or {}

        messages = prompts.build_rewrite_messages(code, bridge_status)
        result = self._chat_with_profile(provider, model, base_url, api_key, messages)
        rewritten_code = extract_python_code(str(result.get("content") or ""))
        return {"ok": bool(rewritten_code), "content": rewritten_code}

    def _profile(self, payload: dict[str, Any]) -> tuple[str, str, str, str]:
        provider = str(payload.get("provider") or "openai_compatible").strip().lower()
        model = str(payload.get("model") or "").strip()
        base_url = str(payload.get("base_url") or payload.get("custom_api_url") or "").strip()
        api_key = str(payload.get("api_key") or payload.get("custom_api_key") or "").strip()
        return provider, model, base_url, api_key

    def _chat_with_profile(
        self,
        provider: str,
        model: str,
        base_url: str,
        api_key: str,
        messages: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if provider == "anthropic":
            return model_api.chat_anthropic(messages, model, base_url, api_key, self.timeout)
        if provider == "gemini":
            return model_api.chat_gemini(messages, model, base_url, api_key, self.timeout)
        if provider in ("openai", "openai_compatible") or base_url or api_key:
            return model_api.chat_openai_compatible(messages, model, base_url, api_key, self.timeout)

        with self._chat_lock:
            return self._ai_client.chat(
                messages,
                provider=provider,
                model=model,
                temperature=0.2,
                timeout=self.timeout,
            )


def extract_python_code(content: str) -> str:
    match = re.search(r"```(?:python)?\s*([\s\S]*?)```", content)
    return match.group(1).strip() if match else content.strip()


def has_silent_exception(code: str) -> bool:
    return bool(
        re.search(r"except\s+(?:hou\.)?\w*(?:Error|Exception)?\s*:\s*(?:\n[ \t]*)?pass\b", code)
        or re.search(r"except\s*:\s*(?:\n[ \t]*)?pass\b", code)
    )

