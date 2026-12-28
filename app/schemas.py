from datetime import datetime
from typing import Annotated, Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

Category = Literal["platform", "protocol", "buy_sell_agent", "mcp_tools", "market_map"]
PostCategory = Literal["briefing", "platform", "protocol", "buy_sell_agent", "mcp_tools", "market_map"]
SourceMode = Literal["rss", "html", "github", "manual", "reddit"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class SourceInput(Strict):
    name: str = Field(min_length=1, max_length=300)
    url: str = Field(max_length=2048)
    mode: SourceMode = "rss"
    channel: str = Field(default="official", max_length=60)
    reason: str = Field(default="", max_length=4000)


class SourcePatch(Strict):
    version: int = Field(ge=1)
    name: str | None = Field(default=None, min_length=1, max_length=300)
    url: str | None = Field(default=None, max_length=2048)
    mode: SourceMode | None = None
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


class ItemIngestInput(Strict):
    url: str = Field(max_length=2048)
    title: str = Field(min_length=1, max_length=1000)
    raw_text: str = Field(min_length=30, max_length=60000)
    source_id: str | None = Field(default=None, max_length=36)
    published_at: datetime | None = None
    published_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    analyze: bool = True


class SourceCheckInput(Strict):
    note: str = Field(default="", max_length=500)


class RunInput(Strict):
    kind: Literal["collection", "discovery", "pilot", "import", "briefing", "article"]
    url: str | None = Field(default=None, max_length=2048)
    limit: int | None = Field(default=None, ge=1, le=5000)
    item_ids: list[str] | None = Field(default=None, min_length=1, max_length=25)
    title: str | None = Field(default=None, min_length=1, max_length=300)
    category: PostCategory | None = None
    auto_publish: bool | None = None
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
    discovery_minute: int = Field(default=0, ge=0, le=59)
    discovery_max_searches: int = Field(ge=1, le=100)
    discovery_max_proposals: int = Field(ge=1, le=100)
    briefing_enabled: bool = False
    briefing_hour: int = Field(default=10, ge=0, le=23)
    briefing_minute: int = Field(default=0, ge=0, le=59)
    briefing_auto_publish: bool = True
    budget_confirmed: bool
    budget_limit_enabled: bool = True
    daily_budget_usd: float | None = Field(ge=0.01, le=1000)
    max_items_per_run: int = Field(ge=0, le=5000)
    max_model_attempts: int = Field(ge=0, le=100)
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


class DailyBriefing(Strict):
    title: str = Field(min_length=4, max_length=300)
    title_en: str = Field(min_length=4, max_length=300)
    excerpt: str = Field(min_length=10, max_length=1000)
    excerpt_en: str = Field(min_length=10, max_length=1000)
    content_md: str = Field(min_length=80, max_length=50000)
    content_en_md: str = Field(min_length=80, max_length=50000)
    players: list[str] = Field(max_length=30)
    tags: list[str] = Field(max_length=20)
    reading_minutes: int = Field(default=4, ge=1, le=30)
    cited_item_ids: list[str] = Field(min_length=1, max_length=30)


class PostInput(Strict):
    slug: str = Field(min_length=2, max_length=160, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    title: str = Field(min_length=1, max_length=300)
    title_en: str = Field(default="", max_length=300)
    excerpt: str = Field(default="", max_length=1000)
    excerpt_en: str = Field(default="", max_length=1000)
    content_md: str = Field(default="", max_length=50000)
    content_en_md: str = Field(default="", max_length=50000)
    category: PostCategory = "briefing"
    players: list[str] = Field(default_factory=list, max_length=30)
    tags: list[str] = Field(default_factory=list, max_length=20)
    source_item_ids: list[str] = Field(default_factory=list, max_length=50)
    author_name: str = Field(default="FeedMob Research", min_length=1, max_length=120)
    reading_minutes: int = Field(default=4, ge=1, le=60)
    featured: bool = False


class PostPatch(Strict):
    version: int = Field(ge=1)
    slug: str | None = Field(default=None, min_length=2, max_length=160, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    title: str | None = Field(default=None, min_length=1, max_length=300)
    title_en: str | None = Field(default=None, max_length=300)
    excerpt: str | None = Field(default=None, max_length=1000)
    excerpt_en: str | None = Field(default=None, max_length=1000)
    content_md: str | None = Field(default=None, max_length=50000)
    content_en_md: str | None = Field(default=None, max_length=50000)
    category: PostCategory | None = None
    players: list[str] | None = Field(default=None, max_length=30)
    tags: list[str] | None = Field(default=None, max_length=20)
    source_item_ids: list[str] | None = Field(default=None, max_length=50)
    author_name: str | None = Field(default=None, min_length=1, max_length=120)
    reading_minutes: int | None = Field(default=None, ge=1, le=60)
    featured: bool | None = None


class DraftFromItemsInput(Strict):
    item_ids: list[str] = Field(min_length=1, max_length=25)
    title: str | None = Field(default=None, min_length=1, max_length=300)
    slug: str | None = Field(default=None, min_length=2, max_length=160, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    category: PostCategory = "briefing"


Day = Annotated[str, Field(pattern=r"^\d{4}-\d{2}-\d{2}$")]
Url = Annotated[str, Field(max_length=2048)]


class ViewsData(Strict):
    views: int = Field(ge=0)
    start: Day
    end: Day


class ExposureData(Strict):
    impressions: int = Field(ge=0)
    clicks: int = Field(ge=0)
    start: Day
    end: Day


class SyncData(Strict):
    start: Day
    end: Day


class PromptData(Strict):
    summary: str = Field(default="", max_length=400)
    question: str = Field(default="", max_length=400)


class SearchResult(Strict):
    url: Url
    title: str = Field(default="", max_length=500)
    score: float | None = None


class SearchData(Strict):
    query: str = Field(min_length=1, max_length=400)
    results: list[SearchResult] = Field(max_length=20)


class IndexData(Strict):
    found: bool
    rank: int | None = Field(default=None, ge=1)
    pages: dict[Literal["en", "zh"], bool] = Field(default_factory=dict)
    method: str = Field(default="", max_length=60)
    note: str = Field(default="", max_length=300)


class AnswerData(Strict):
    question: str = Field(min_length=1, max_length=600)
    sources: list[Url] = Field(default_factory=list, max_length=100)
    seen: list[Url] = Field(default_factory=list, max_length=200)
    note: str = Field(default="", max_length=300)


class CitationData(Strict):
    question: str = Field(default="", max_length=600)
    where: str = Field(default="", max_length=200)


PERFORMANCE_DATA = {"views": ViewsData, "exposure": ExposureData, "sync": SyncData, "prompt": PromptData, "search": SearchData,
                    "index": IndexData, "answer": AnswerData, "citation": CitationData}


class PerformanceInput(Strict):
    kind: Literal["views", "exposure", "sync", "prompt", "search", "index", "answer", "citation"]
    engine: str = Field(default="", max_length=30, pattern=r"^[a-z0-9_]*$")
    variant: Literal["", "question", "summary", "daily", "manual"] = ""
    slug: str = Field(default="", max_length=160)
    ref: str = Field(min_length=1, max_length=60, pattern=r"^[A-Za-z0-9_.+:-]+$")
    measured_at: AwareDatetime
    data: (ViewsData | ExposureData | SyncData | PromptData | SearchData | IndexData | AnswerData | CitationData)

    @model_validator(mode="before")
    @classmethod
    def data_matches_kind(cls, value):
        """Validate `data` against the model named by `kind`; the shapes overlap, so a plain union could pick wrongly."""
        if isinstance(value, dict) and value.get("kind") in PERFORMANCE_DATA and isinstance(value.get("data"), dict):
            return {**value, "data": PERFORMANCE_DATA[value["kind"]].model_validate(value["data"])}
        return value

    @model_validator(mode="after")
    def article_required(self):
        if self.kind != "sync" and not self.slug:
            raise ValueError("缺少文章 slug")
        return self


class PerformanceBatch(Strict):
    records: list[PerformanceInput] = Field(default_factory=list, max_length=500)
    remove: list[Annotated[str, Field(max_length=320)]] = Field(default_factory=list, max_length=500)    # kind:engine:variant:slug:ref
