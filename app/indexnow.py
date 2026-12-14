"""IndexNow: tell participating search engines (Bing, Yandex, ...) that a public URL is new or changed.

The key is read from the INDEXNOW_KEY environment variable and is never stored in code or the
database. Without it every function here is a no-op. Submission happens after the database commit,
in a background thread, and failures are only logged, so saving an article never depends on it.
"""
import logging
import threading
from urllib.parse import urlsplit

import httpx
from sqlalchemy import event

from app.blog_seo import article_urls
from app.config import config
from app.models import Session

ENDPOINT = "https://api.indexnow.org/indexnow"
MAX_URLS = 100
log = logging.getLogger(__name__)


def enabled():
    return bool(config().indexnow_key)


def key_file_body(name):
    """Body for GET /<name>.txt: the key itself, only when name is the configured key."""
    key = config().indexnow_key
    return key if key and name == key else None


def submit(urls):
    """POST the URL list. Returns True on 2xx. Never raises."""
    cfg = config()
    key = cfg.indexnow_key
    urls = list(dict.fromkeys(urls))[:MAX_URLS]
    if not key or not urls:
        return False
    origin = cfg.public_url.rstrip("/")
    payload = {"host": urlsplit(origin).netloc, "key": key, "keyLocation": f"{origin}/{key}.txt", "urlList": urls}
    try:
        response = httpx.post(ENDPOINT, json=payload, timeout=5.0)
        if response.status_code >= 300:
            log.warning("IndexNow rejected submission: HTTP %s", response.status_code)
            return False
        return True
    except Exception as exc:  # network errors must never affect publishing
        log.warning("IndexNow submission failed: %s", type(exc).__name__)
        return False


def public_urls(post):
    """URLs a reader can open right now (empty unless published and not deleted)."""
    if not enabled() or post.status != "published" or post.deleted_at:
        return []
    return list(article_urls(post).values())


def queue_urls(db, urls):
    """Remember URLs; they are sent once the surrounding transaction commits (dropped on rollback)."""
    urls = [url for url in urls if url]
    if urls and enabled():
        db.info.setdefault("indexnow_urls", []).extend(urls)


def queue_post(db, post):
    """Remember a published post's URLs, e.g. after an automatic publication."""
    queue_urls(db, public_urls(post))


# At most a few submissions run at once; extra ones are dropped (and logged) instead of piling up threads.
_slots = threading.BoundedSemaphore(4)


def _run(urls):
    try:
        submit(urls)
    finally:
        _slots.release()


def _start_background(urls):
    if not _slots.acquire(blocking=False):
        log.warning("IndexNow submission skipped: too many in flight")
        return
    try:
        threading.Thread(target=_run, args=(urls,), daemon=True, name="indexnow").start()
    except BaseException as exc:  # e.g. "can't start new thread"; the commit has already succeeded
        _slots.release()
        log.warning("IndexNow submission not started: %s", type(exc).__name__)


@event.listens_for(Session, "after_commit")
def _send_after_commit(db):
    urls = db.info.pop("indexnow_urls", None)
    if urls and enabled():
        _start_background(list(dict.fromkeys(urls)))


@event.listens_for(Session, "after_rollback")
def _forget_after_rollback(db):
    db.info.pop("indexnow_urls", None)
