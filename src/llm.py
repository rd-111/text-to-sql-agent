"""Language model setup and text invocation helpers."""

import re
import os
from typing import Any

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

from src.config import (
    GEMINI_MODEL,
    LLM_PROVIDER,
    SARVAM_BASE_URL,
    SARVAM_MODEL,
)


def _sanitized_error_message(error: Exception) -> str:
    """Return a truncated exception message with configured keys redacted."""
    message = str(error)
    for key_name in ("SARVAM_API_KEY", "GOOGLE_API_KEY"):
        api_key = os.getenv(key_name)
        if api_key:
            message = message.replace(api_key, "[REDACTED]")
    return f"{type(error).__name__}: {message[:200]}"


def get_llm() -> Any:
    """Create the configured chat model."""
    try:
        if LLM_PROVIDER.lower() == "sarvam":
            api_key = os.getenv("SARVAM_API_KEY")
            if not api_key:
                raise ValueError("SARVAM_API_KEY is not set")
            return ChatOpenAI(
                api_key=api_key,
                base_url=SARVAM_BASE_URL,
                model=SARVAM_MODEL,
                temperature=0,
            )
        if LLM_PROVIDER.lower() in {"gemini", "google"}:
            api_key = os.getenv("GOOGLE_API_KEY")
            if not api_key:
                raise ValueError("GOOGLE_API_KEY is not set")
            return ChatGoogleGenerativeAI(
                google_api_key=api_key,
                model=GEMINI_MODEL,
                temperature=0,
            )
        raise ValueError(f"Unsupported LLM_PROVIDER: {LLM_PROVIDER}")
    except Exception as e:
        raise RuntimeError(_sanitized_error_message(e)) from None


def llm_text(prompt: str) -> str:
    """Invoke the configured model and return cleaned text."""
    try:
        response = get_llm().invoke(prompt)
        content = response.content
        if isinstance(content, str):
            text = content
        elif isinstance(content, list):
            text = "".join(
                block.get("text", "") if isinstance(block, dict) else str(block)
                for block in content
            )
        else:
            text = str(content)
        return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE).strip()
    except Exception as e:
        raise RuntimeError(_sanitized_error_message(e)) from None
