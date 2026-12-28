from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Literal
import logging

# Provider URLs and request headers may contain credentials.
for logger_name in ("httpx", "httpx2", "httpcore", "httpcore2"):
    logging.getLogger(logger_name).setLevel(logging.WARNING)


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "postgresql+psycopg://intake:intake@127.0.0.1:55433/intake"
    public_url: str = "http://localhost:8000"
    environment: str = "production"
    google_client_id: str = ""
    google_domain: str = "feedmob.com"
    gtm_container_id: str = Field(default="", pattern=r"^(?:GTM-[A-Z0-9]+)?$")
    indexnow_key: str = Field(default="", pattern=r"^(?:[A-Za-z0-9-]{8,128})?$")
    approver_email: str = "kaz@feedmob.com"
    model_base_url: str = "https://api.openai.com/v1"
    model_api_key: str = ""
    model_name: str = ""
    model_max_output_tokens: int | None = Field(default=None, ge=256, le=200000)
    model_request_timeout: int = Field(default=300, ge=10, le=1800)
    model_source_char_limit: int = Field(default=12000, ge=1000, le=100000)
    model_input_usd_per_million: float | None = Field(default=None, ge=0)
    model_output_usd_per_million: float | None = Field(default=None, ge=0)
    brave_api_key: str = ""
    search_usd_per_query: float | None = Field(default=None, ge=0)
    tikhub_api_key: str = ""
    tikhub_reddit_usd_per_request: float | None = Field(default=None, ge=0)
    # Article performance page: the public site being measured, and the two optional server-side data sources.
    performance_site_url: str = "https://agentic-ads.techmob.net"
    tavily_api_key: str = ""
    gsc_service_account_b64: str = ""
    # Reads the public pages of the competitors listed in app/rivals.py every six hours.
    rivals_enabled: bool = False
    session_hours: int = 12
    dev_login: bool = False
    public_dns_mode: Literal["system", "cloudflare_doh"] = "system"

    def validate_runtime(self):
        if self.dev_login and (self.environment != "development" or
                               self.public_url not in {"http://localhost:8000", "http://127.0.0.1:8000"}):
            raise RuntimeError("Development login is only allowed on the local development origin")


@lru_cache
def config():
    result = Config()
    result.validate_runtime()
    return result
