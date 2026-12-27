from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MONITOR_", env_file=".env", extra="ignore")
    app_name: str = "Infra Monitor"
    default_timeout: float = 5.0
    log_level: str = "INFO"
    max_concurrency: int = Field(default=10, ge=1, le=100)
    check_interval_sec: int = Field(default=15, ge=1)
    database_url: str = "sqlite+aiosqlite:///./data/monitor.db"
    webhook_url: str | None = None
    failure_threshold: int = Field(default=3, ge=1)

class TargetConfig(BaseModel):
    name: str = Field(min_length=1)
    type: Literal["http", "tcp"] = "http"
    host: str
    port: int | None = Field(default=None, ge=1, le=65535)
    expected_status: int = Field(default=200, ge=100, le=599)
    timeout: float = Field(default=3.0, gt=0)
    enabled: bool = True
    tags: list[str] = Field(default_factory=list)

@dataclass
class CheckResult:
    target_name: str
    is_healthy: bool
    latency_ms: float
    details: str
    checked_at: datetime
