from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Category = Literal["platform", "protocol", "buy_sell_agent", "mcp_tools", "market_map"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class SourceInput(Strict):
    name: str = Field(min_length=1, max_length=300)
    url: str = Field(max_length=2048)
    mode: Literal["rss", "html", "github", "manual"] = "rss"
    channel: str = Field(default="official", max_length=60)
    reason: str = Field(default="", max_length=4000)


class SourcePatch(Strict):
    version: int = Field(ge=1)
    name: str | None = Field(default=None, min_length=1, max_length=300)
    url: str | None = Field(default=None, max_length=2048)
    mode: Literal["rss", "html", "github", "manual"] | None = None
    reason: str | None = Field(default=None, max_length=4000)


class Revision(Strict):
    version: int = Field(ge=1)


class ItemPatch(Strict):
    version: int = Field(ge=1)
    title: str | None = Field(default=None, min_length=1, max_length=1000)
    summary_zh: str | None = Field(default=None, max_length=5000)
    summary_en: str | None = Field(default=None, max_length=5000)
    angle_zh: str | None = Field(default=None, max_length=3000)
    angle_en: str | None = Field(default=None, max_length=3000)
    category: Category | None = None
    status: Literal["candidate", "needs_verification", "dismissed", "archived"] | None = None
    maturity: Literal["announced", "beta", "release_candidate", "available"] | None = None
    published_at: datetime | None = None
    players: list[str] | None = Field(default=None, max_length=30)
    tags: list[str] | None = Field(default=None, max_length=20)


class LinkInput(Strict):
    url: str = Field(max_length=2048)


class RunInput(Strict):
    kind: Literal["collection", "discovery", "pilot", "import"]
    url: str | None = Field(default=None, max_length=2048)
    limit: int | None = Field(default=None, ge=1, le=50)
    idempotency_key: str = Field(min_length=8, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")


class SettingsInput(Strict):
    version: int = Field(ge=1)
    collection_enabled: bool
    collection_hour: int = Field(ge=0, le=23)
    collection_minute: int = Field(ge=0, le=59)
    collection_weekdays: list[int] = Field(min_length=1, max_length=7)
    discovery_enabled: bool
    discovery_frequency: Literal["weekly", "weekdays", "daily"] = "weekly"
    discovery_weekday: int = Field(ge=0, le=6)
    discovery_hour: int = Field(ge=0, le=23)
    discovery_max_searches: int = Field(ge=1, le=100)
    discovery_max_proposals: int = Field(ge=1, le=100)
    budget_confirmed: bool
    daily_budget_usd: float | None = Field(ge=0.01, le=1000)
    max_items_per_run: int = Field(ge=1, le=500)
    max_model_attempts: int = Field(ge=1, le=3)
    discovery_queries: list[str] = Field(min_length=1, max_length=100)


class KeyInput(Strict):
    name: str = Field(min_length=1, max_length=100)
    scope: Literal["read", "write"] = "write"


class Analysis(Strict):
    relevant: bool
    summary_zh: str = Field(min_length=1, max_length=3000)
    summary_en: str = Field(min_length=1, max_length=3000)
    angle_zh: str = Field(min_length=1, max_length=2000)
    angle_en: str = Field(min_length=1, max_length=2000)
    category: Category
    players: list[str] = Field(max_length=30)
    maturity: Literal["announced", "beta", "release_candidate", "available"] | None
    evidence: str = Field(min_length=15, max_length=1000)
    tags: list[str] = Field(max_length=20)
