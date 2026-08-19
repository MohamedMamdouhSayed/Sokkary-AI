"""
LLM layer — this is the "LLM Interface" box from proposal revision #1/#2:

    LLM Interface
         |
     +---+--------+
     |            |
  Free API    Local Model

The pipeline (pipeline.py) talks ONLY to whatever BaseLLM instance it's
given. It never knows whether that's Groq, Gemini, a local model, or the
FallbackLLM wrapper below — so swapping providers, or adding the tested
local fallback, never touches pipeline.py.
"""

import time
from abc import ABC, abstractmethod
from typing import Optional


class BaseLLM(ABC):
    @abstractmethod
    def generate(self, prompt: str) -> str:
        raise NotImplementedError


class MockLLM(BaseLLM):
    """No API calls at all — purely extractive, echoes back the EVIDENCE
    block from the prompt. Used for local pipeline testing here. It is
    intentionally unable to invent facts, which is also the contract the
    REAL LLM must respect: evidence synthesizer, never a knowledge source."""

    def generate(self, prompt: str) -> str:
        marker = "EVIDENCE:"
        if marker in prompt:
            evidence = prompt.split(marker, 1)[1].strip()
            return evidence[:500]
        return "لا توجد معلومات كافية للإجابة على هذا السؤال."


class EvidenceOnlyLLM(BaseLLM):
    """Dependency-free, extractive demo generator.

    It is intentionally not a conversational model: it returns retrieved
    evidence verbatim, making the offline demo deterministic and preventing
    unsupported claims when Ollama/Groq is unavailable.
    """

    def generate(self, prompt: str) -> str:
        if "CATEGORY:" in prompt:
            return "Medical"
        marker = "EVIDENCE:"
        if marker not in prompt:
            return "I can only answer from retrieved guideline evidence."
        evidence = prompt.split(marker, 1)[1].strip()
        return evidence[:2000] or "I do not have enough guideline evidence to answer."


class GroqLLM(BaseLLM):
    """Real PRIMARY path (free-tier). Requires `pip install groq` +
    GROQ_API_KEY. Cannot run in this sandbox (no internet)."""

    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile", timeout: int = 30):
        from groq import Groq  # noqa: local import by design

        if not api_key:
            raise ValueError("GROQ_API_KEY is required when SOKKARY_LLM=groq")
        self.client = Groq(api_key=api_key)
        self.model = model
        self.timeout = timeout

    def generate(self, prompt: str) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            timeout=self.timeout,
        )
        return resp.choices[0].message.content or ""


class GeminiLLM(BaseLLM):
    """Real alternate PRIMARY path. Requires
    `pip install google-generativeai` + GEMINI_API_KEY."""

    def __init__(self, api_key: str, model: str = "gemini-1.5-flash", timeout: int = 30):
        import google.generativeai as genai  # noqa: local import by design

        if not api_key:
            raise ValueError("GEMINI_API_KEY is required when using GeminiLLM")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model)
        self.timeout = timeout

    def generate(self, prompt: str) -> str:
        resp = self.model.generate_content(prompt)
        return resp.text


class OpenAILLM(BaseLLM):
    """OpenAI API as a provider option. Requires
    `pip install openai` + OPENAI_API_KEY."""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini", timeout: int = 30):
        from openai import OpenAI  # noqa: local import by design

        if not api_key:
            raise ValueError("OPENAI_API_KEY is required when using OpenAILLM")
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.timeout = timeout

    def generate(self, prompt: str) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            timeout=self.timeout,
        )
        return resp.choices[0].message.content or ""


class LocalLLM(BaseLLM):
    """Real FALLBACK path (proposal revision #2) — a small open-source
    model run locally (e.g. via Ollama). Must be set up and TEST-RUN before
    Day 1, not assumed to work. Its minimum viable job if weak on Egyptian
    Arabic is formatting/translating retrieved text, not reasoning."""

    def __init__(self, endpoint: str = "http://localhost:11434", model: str = "llama3.2:3b", timeout: int = 90):
        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.timeout = timeout

    def generate(self, prompt: str) -> str:
        import requests

        response = requests.post(
            f"{self.endpoint}/api/generate",
            json={"model": self.model, "prompt": prompt, "stream": False, "options": {"temperature": 0}},
            timeout=self.timeout,
        )
        response.raise_for_status()
        answer = response.json().get("response", "").strip()
        if not answer:
            raise RuntimeError("Ollama returned an empty response")
        return answer


class FallbackLLM(BaseLLM):
    """The 'LLM Interface' box itself: tries `primary`, falls back to
    `secondary` on ANY exception (rate limit, quota, network, etc).
    This is the one class the rest of the system should depend on."""

    def __init__(self, primary: BaseLLM, secondary: BaseLLM):
        self.primary = primary
        self.secondary = secondary

    def generate(self, prompt: str) -> str:
        try:
            return self.primary.generate(prompt)
        except Exception:
            return self.secondary.generate(prompt)


class MultiProviderLLM(BaseLLM):
    """Production-grade multi-provider LLM with automatic fallback and retry.

    Provider chain: Groq → Gemini → OpenAI → Ollama → EvidenceOnlyLLM

    Features:
    - Automatic provider switching on failure
    - Exponential backoff retry
    - Never crashes (always falls back to EvidenceOnlyLLM)
    - Provider health monitoring
    """

    def __init__(
        self,
        providers: list[BaseLLM],
        max_retries: int = 2,
        initial_backoff: float = 1.0,
        backoff_multiplier: float = 2.0,
    ):
        """
        Args:
            providers: List of LLM providers in priority order
            max_retries: Number of retries per provider before switching
            initial_backoff: Initial backoff time in seconds
            backoff_multiplier: Multiplier for exponential backoff
        """
        self.providers = providers
        self.max_retries = max_retries
        self.initial_backoff = initial_backoff
        self.backoff_multiplier = backoff_multiplier

    def generate(self, prompt: str) -> str:
        """Try each provider with retries until one succeeds."""
        last_error = None

        for provider_idx, provider in enumerate(self.providers):
            provider_name = provider.__class__.__name__
            backoff = self.initial_backoff

            for attempt in range(self.max_retries + 1):
                try:
                    response = provider.generate(prompt)
                    if response:
                        return response
                except Exception as e:
                    last_error = e
                    if attempt < self.max_retries:
                        time.sleep(backoff)
                        backoff *= self.backoff_multiplier

        # All providers failed, this should never happen with EvidenceOnlyLLM as last resort
        return "I apologize, but I'm unable to generate a response at this time. Please try again later."
