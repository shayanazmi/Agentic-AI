"""Configuration, secret loading (.env and Google Colab Secrets), and NVIDIA NIM client factory."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from autogen_core.models import ModelFamily, ModelInfo
from autogen_ext.models.openai import OpenAIChatCompletionClient
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT_DIR = BASE_DIR / "outputs"
DEFAULT_LOG_DIR = BASE_DIR / "logs"

NVIDIA_NIM_BASE_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_NIM_MODEL = "nvidia/nemotron-3.5-bolt-e4b"

DEFAULT_MAX_ROUND = 10
DEFAULT_MAX_MESSAGES = 12
DEFAULT_TOKEN_BUDGET = 12000
DEFAULT_MAX_REFINEMENTS = 2
DEFAULT_TURN_TIMEOUT_SEC = 60.0
DEFAULT_MAX_RETRIES = 2
TERMINATION_TOKEN = "FINAL_SYNTHESIS_COMPLETE"

_SECRET_PATTERNS = (
    re.compile(r"nvapi-[A-Za-z0-9_-]{8,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{8,}"),
)


@dataclass(frozen=True)
class RuntimeSettings:
    """Resolved runtime configuration for NVIDIA NIM and orchestration bounds."""

    api_key: str | None
    base_url: str = NVIDIA_NIM_BASE_URL
    model: str = NVIDIA_NIM_MODEL
    max_round: int = DEFAULT_MAX_ROUND
    max_messages: int = DEFAULT_MAX_MESSAGES
    token_budget: int = DEFAULT_TOKEN_BUDGET
    max_refinements: int = DEFAULT_MAX_REFINEMENTS
    turn_timeout_sec: float = DEFAULT_TURN_TIMEOUT_SEC
    max_retries: int = DEFAULT_MAX_RETRIES

    @property
    def has_live_api(self) -> bool:
        return bool(self.api_key)


def load_nvidia_api_key() -> str | None:
    """Load NVIDIA_API_KEY from Google Colab Secrets, local .env, or parent .env."""
    # Check Google Colab userdata first when executing inside Colab
    try:
        from google.colab import userdata  # type: ignore

        colab_key = (userdata.get("NVIDIA_API_KEY") or "").strip()
        if colab_key and not colab_key.startswith("nvapi-your-"):
            return colab_key
    except Exception:
        pass

    for env_path in (BASE_DIR / ".env", BASE_DIR.parent / ".env"):
        if env_path.exists():
            load_dotenv(env_path, override=False)

    api_key = os.getenv("NVIDIA_API_KEY", "").strip()
    if not api_key or api_key.startswith("nvapi-your-"):
        return None
    return api_key


def mask_secrets(text: str, extra_secret: str | None = None) -> str:
    """Redact API keys and secret tokens from logs or error messages."""
    masked = text
    if extra_secret and len(extra_secret) >= 6:
        masked = masked.replace(extra_secret, "***MASKED_API_KEY***")
    for pattern in _SECRET_PATTERNS:
        masked = pattern.sub("***MASKED_API_KEY***", masked)
    return masked


def load_settings(enable_ai: bool = True) -> RuntimeSettings:
    """Build RuntimeSettings with optional NVIDIA_API_KEY resolution."""
    api_key = load_nvidia_api_key() if enable_ai else None
    model = os.getenv("NVIDIA_NIM_MODEL", NVIDIA_NIM_MODEL).strip() or NVIDIA_NIM_MODEL
    base_url = os.getenv("NVIDIA_NIM_BASE_URL", NVIDIA_NIM_BASE_URL).strip() or NVIDIA_NIM_BASE_URL
    return RuntimeSettings(api_key=api_key, base_url=base_url, model=model)


def create_nim_model_client(settings: RuntimeSettings) -> OpenAIChatCompletionClient:
    """Create an AutoGen OpenAIChatCompletionClient configured for NVIDIA NIM."""
    if not settings.api_key:
        raise ValueError("NVIDIA_API_KEY is missing; cannot initialize live NIM client.")

    # Non-OpenAI models require explicit ModelInfo in autogen-ext
    model_info = ModelInfo(
        vision=False,
        function_calling=True,
        json_output=True,
        family=ModelFamily.UNKNOWN,
        structured_output=True,
    )
    return OpenAIChatCompletionClient(
        model=settings.model,
        api_key=settings.api_key,
        base_url=settings.base_url,
        timeout=settings.turn_timeout_sec,
        max_retries=0,
        temperature=0.2,
        max_tokens=1024,
        model_info=model_info,
    )
