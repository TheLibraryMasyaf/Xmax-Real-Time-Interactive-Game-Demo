"""Central configuration for the AI Game engine."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class LLMConfig:
    """Configuration for the LLM API client."""

    api_key: str = field(
        default_factory=lambda: os.getenv("AI_GAME_API_KEY", "")
    )
    base_url: str = field(
        default_factory=lambda: os.getenv(
            "AI_GAME_BASE_URL", "https://api.openai.com/v1"
        )
    )
    model: str = field(
        default_factory=lambda: os.getenv("AI_GAME_MODEL", "gpt-4o-mini")
    )
    max_tokens: int = 1024
    temperature: float = 0.8
    timeout: float = 30.0
    max_retries: int = 3


@dataclass
class DramaConfig:
    """Configuration for the Drama Manager."""

    max_context_turns: int = 20
    acts: list[str] = field(
        default_factory=lambda: ["setup", "confrontation", "resolution"]
    )
    tension_decay_rate: float = 0.02
    min_tension: float = 0.0
    max_tension: float = 1.0
    beat_timeout_seconds: float = 120.0


@dataclass
class EmotionConfig:
    """Configuration for the emotion / affinity model."""

    affinity_range: tuple[float, float] = (-1.0, 1.0)
    emotion_dimensions: list[str] = field(
        default_factory=lambda: [
            "joy",
            "sadness",
            "anger",
            "fear",
            "surprise",
            "trust",
        ]
    )
    decay_per_turn: float = 0.05
    max_self_awareness: float = 1.0


@dataclass
class VideoConfig:
    """Configuration for the video generation layer (Xmax 2.0 mock by default)."""

    enabled: bool = False
    mock_mode: bool = True
    target_fps: int = 24
    resolution: tuple[int, int] = (1280, 720)
    max_generation_time_ms: int = 700


@dataclass
class GameConfig:
    """Top-level game configuration."""

    llm: LLMConfig = field(default_factory=LLMConfig)
    drama: DramaConfig = field(default_factory=DramaConfig)
    emotion: EmotionConfig = field(default_factory=EmotionConfig)
    video: VideoConfig = field(default_factory=VideoConfig)
    data_dir: Path = field(
        default_factory=lambda: Path(__file__).parent.parent / "data"
    )
    log_level: str = "INFO"
    debug_mode: bool = False

    @classmethod
    def from_env(cls) -> "GameConfig":
        """Load config from environment variables with sensible defaults."""
        return cls(
            llm=LLMConfig(),
            drama=DramaConfig(),
            emotion=EmotionConfig(),
            video=VideoConfig(),
            debug_mode=os.getenv("AI_GAME_DEBUG", "false").lower() == "true",
            log_level=os.getenv("AI_GAME_LOG_LEVEL", "INFO"),
        )


# Global config instance
config = GameConfig.from_env()
