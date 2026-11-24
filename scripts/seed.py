"""Idempotent bootstrap: creates proposed sources only, never approves or enables jobs."""
import argparse
from sqlalchemy import select
from app.models import Session, Source, Settings, DEFAULTS

SOURCES = [
    ("IAB Tech Lab", "https://iabtechlab.com/feed/", "rss", "official"),
    ("Google Ads Developer Blog", "https://developers.google.com/ads/blog/rss.xml", "rss", "official"),
    ("AdCP 官方版本记录", "https://raw.githubusercontent.com/adcontextprotocol/adcp/main/docs/reference/release-notes.mdx", "github", "official"),
    ("Meta 广告动态", "https://www.facebook.com/business/news", "html", "official"),
    ("TikTok for Business", "https://ads.tiktok.com/business/en/blog", "html", "official"),
    ("OpenAI 产品动态", "https://openai.com/news/", "html", "official"),
    ("Amazon Ads", "https://advertising.amazon.com/library/news", "html", "official"),
    ("The Trade Desk", "https://www.thetradedesk.com/us/news", "html", "official"),
    ("PubMatic", "https://pubmatic.com/news/", "html", "official"),
    ("Magnite", "https://www.magnite.com/blog/", "html", "official"),
    ("Yahoo DSP", "https://www.yahooinc.com/press", "html", "official"),
    ("Viant", "https://www.viantinc.com/insights/press-releases/", "html", "official"),
    ("Reddit r/adops", "https://www.reddit.com/r/adops/", "manual", "Reddit"),
    ("IAB Tech Lab on X", "https://x.com/IABTechLab", "manual", "X"),
    ("Meta for Business Instagram", "https://www.instagram.com/metaforbusiness/", "manual", "Instagram"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--settings-only", action="store_true")
    args = parser.parse_args()
    with Session.begin() as db:
        if db.get(Settings, 1) is None:
            db.add(Settings(id=1, data=DEFAULTS.copy()))
        if not args.settings_only:
            for name, url, mode, channel in SOURCES:
                if not db.scalar(select(Source.id).where(Source.url == url)):
                    db.add(Source(name=name, url=url, mode=mode, channel=channel, proposed_by="bootstrap",
                        reason="初始来源建议。请确认身份、地址和适用采集方式后批准。官方RSS和AdCP版本记录已做访问验证；其他来源尚需验证解析覆盖。"))
    print("Bootstrap complete; sources remain proposed, schedules unchanged.")


if __name__ == "__main__":
    main()
