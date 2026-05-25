"""Ollama / OpenAI adapter."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List

from .config import settings


class BaseLLM(ABC):
    @abstractmethod
    def chat(self, messages: List[dict], temperature: float = 0.0) -> str: ...


class OllamaLLM(BaseLLM):
    def __init__(self, model=None, base_url=None):
        import ollama
        self.model = model or settings.ollama_model
        self._client = ollama.Client(host=base_url or settings.ollama_base_url)

    def chat(self, messages, temperature=0.0):
        resp = self._client.chat(
            model=self.model, messages=messages,
            options={"temperature": temperature},
        )
        return resp["message"]["content"]


class OpenAILLM(BaseLLM):
    def __init__(self, model=None, api_key=None):
        from openai import OpenAI
        self.model = model or settings.openai_model
        self._client = OpenAI(api_key=api_key or settings.openai_api_key)

    def chat(self, messages, temperature=0.0):
        resp = self._client.chat.completions.create(
            model=self.model, messages=messages, temperature=temperature,
        )
        return resp.choices[0].message.content or ""


def get_llm() -> BaseLLM:
    provider = settings.llm_provider.lower().strip()
    if provider == "openai":
        if not settings.openai_api_key:
            raise RuntimeError("LLM_PROVIDER=openai but OPENAI_API_KEY is not set")
        return OpenAILLM()
    return OllamaLLM()
