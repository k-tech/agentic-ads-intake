import json
from datetime import datetime, timezone
from urllib.parse import urlsplit
from fastapi import HTTPException
from types import SimpleNamespace
from sqlalchemy import select, func, or_
from sqlalchemy.orm import load_only
from app.auth import principal, require_write, require_human, issue
from app import blog_render, indexnow
from app.config import config
from app.blog_seo import article_urls, edition_title, edition_excerpt, english_copy, english_markdown
from app.models import Source, Item, Run, Settings, Usage, Audit, Credential, BlogPost, serialize, now, DEFAULTS
from app.schemas import SourceInput, SourcePatch, ItemPatch, ItemIngestInput, SettingsInput, RunInput, PostInput, PostPatch, DraftFromItemsInput
from app.fetch import FetchError, canonical_url, validate_public_url, fingerprint
from app.reddit import subreddit_name


def audit(db, action, obj):
    db.add(Audit(actor=principal().actor, action=action, entity_id=str(obj.id), snapshot=serialize(obj)))


def get(db, cls, id):
    row = db.get(cls, id)
    if row is None:
        raise HTTPException(404, "记录不存在")
    return row


def expect(row, version):
    if row.version != version:
        raise HTTPException(409, "记录已被其他操作更新，请刷新后重试")


def require_approver():
    p = require_human()
    if p.email.casefold() != config().approver_email.casefold():
        raise HTTPException(403, "只有指定审批人可以批准来源或确认预算")
    return p


def _source_item_stats(db) -> dict[str, tuple[datetime | None, int]]:
    rows = db.execute(
        select(Item.source_id, func.max(Item.collected_at), func.count(Item.id))
        .where(Item.deleted_at.is_(None), Item.source_id.is_not(None))
        .group_by(Item.source_id)
    ).all()
    return {sid: (last_at, int(cnt)) for sid, last_at, cnt in rows if sid}


def list_sources(db, status=None, deleted=False):
    principal()
    q = select(Source).where(Source.deleted_at.is_not(None) if deleted else Source.deleted_at.is_(None))
    if status:
        q = q.where(Source.status == status)
    stats = _source_item_stats(db)
    out = []
    for s in db.scalars(q.order_by(Source.created_at.desc())):
        data = serialize(s)
        last_at, cnt = stats.get(s.id, (None, 0))
        data["last_item_at"] = last_at.isoformat() if last_at else None
        data["item_count"] = cnt
        out.append(data)
    return out


def propose_source(db, data: SourceInput):
    p = require_write()
    url = canonical_url(data.url)
    validate_source_mode(url, data.mode)
    validate_public_url(url)
    existing = db.scalar(select(Source).where(Source.url == url))
    if existing:
        return serialize(existing)
    values = {**data.model_dump(), "url": url}
    if data.mode == "reddit":
        values["channel"] = "Reddit"
    row = Source(**values, status="proposed", proposed_by=p.actor)
    db.add(row)
    db.flush()
    audit(db, "source.propose", row)
    return serialize(row)


def validate_source_mode(url, mode):
    if mode == "reddit":
        try:
            subreddit_name(url)
        except FetchError as exc:
            raise HTTPException(422, str(exc)) from exc


def update_source(db, id, data: SourcePatch):
    require_write()
    row = get(db, Source, id)
    expect(row, data.version)
    values = data.model_dump(exclude_unset=True, exclude={"version"})
    if any(v is None for v in values.values()):
        raise HTTPException(422, "来源字段不能设为空")
    if "url" in values:
        values["url"] = canonical_url(values["url"])
        validate_public_url(values["url"])
    mode = values.get("mode", row.mode)
    validate_source_mode(values.get("url", row.url), mode)
    if mode == "reddit":
        values["channel"] = "Reddit"
    if ("url" in values and values["url"] != row.url) or ("mode" in values and values["mode"] != row.mode):
        row.status, row.approved_by, row.notified_at = "proposed", None, None
        row.notification_attempts = 0
    for key, value in values.items():
        setattr(row, key, value)
    db.flush()
    audit(db, "source.update", row)
    return serialize(row)


def decide_source(db, id, decision, version):
    require_approver()
    row = get(db, Source, id)
    expect(row, version)
    if row.deleted_at:
        raise HTTPException(409, "请先恢复已删除的来源")
    if decision == "approve":
        if row.status != "proposed":
            raise HTTPException(409, "仅可批准待审批来源")
        validate_public_url(row.url)
        row.status, row.approved_by = "approved", principal().email
    elif decision == "reject":
        row.status, row.approved_by = "rejected", None
    elif decision == "pause":
        row.status, row.approved_by = "paused", None
    elif decision == "resubmit":
        row.status, row.approved_by, row.notified_at = "proposed", None, None
        row.notification_attempts = 0
    else:
        raise HTTPException(422, "未知来源操作")
    db.flush()
    audit(db, f"source.{decision}", row)
    return serialize(row)


def toggle_deleted(db, cls, id, version, restore=False):
    require_write()
    row = get(db, cls, id)
    expect(row, version)
    urls_before = indexnow.public_urls(row) if cls is BlogPost else []
    row.deleted_at = None if restore else now()
    if cls is Source and restore:
        row.status, row.approved_by, row.notified_at = "proposed", None, None
    if cls is BlogPost and restore:
        row.status = "draft"
    db.flush()
    audit(db, f"{cls.__tablename__}.{'restore' if restore else 'delete'}", row)
    if cls is BlogPost:
        indexnow.queue_urls(db, urls_before)  # a deleted post's URLs now answer 404
    return serialize(row)


def list_items(db, q="", category=None, status=None, source_id=None, deleted=False,
               limit=50, offset=0, since=None):
    principal()
    query = select(Item).where(Item.deleted_at.is_not(None) if deleted else Item.deleted_at.is_(None))
    if q:
        pattern = "%" + q.replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.where(or_(Item.title.ilike(pattern), Item.summary_zh.ilike(pattern), Item.summary_en.ilike(pattern)))
    if category:
        query = query.where(Item.category == category)
    if status:
        query = query.where(Item.status == status)
    if source_id:
        query = query.where(Item.source_id == source_id)
    if since:
        query = query.where(Item.collected_at >= since)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(Item.collected_at.desc()).limit(min(max(limit, 1), 100)).offset(max(offset, 0)))
    return {"total": total, "items": [serialize(i) for i in rows]}


def update_item(db, id, data: ItemPatch):
    require_write()
    row = get(db, Item, id)
    expect(row, data.version)
    values = data.model_dump(exclude_unset=True, exclude={"version"})
    for key, value in values.items():
        if value is None and key not in {"published_at", "maturity", "category"}:
            raise HTTPException(422, f"{key} 不能设为空")
        if key == "published_at" and value is not None and value.tzinfo is None:
            raise HTTPException(422, "发布日期必须包含时区")
        setattr(row, key, value)
    if row.status == "candidate" and not (row.summary_zh and row.summary_en and row.angle_zh and row.angle_en and row.category):
        raise HTTPException(422, "候选选题需要双语摘要、选题理由和分类")
    row.manually_edited = True
    row.verification = "human_edited"
    db.flush()
    audit(db, "item.update", row)
    return serialize(row)


def ingest_item(db, data: ItemIngestInput):
    """Ingest a pre-fetched public item (e.g. from an external browser agent) with raw_text already populated.

    Deduplicates by canonical URL, refreshes the associated approved source's last_success_at,
    and optionally queues built-in AI analysis (which skips server-side HTTP fetch when raw_text is present).
    """
    p = require_write()
    url = validate_public_url(data.url)
    if data.published_at is not None and data.published_at.tzinfo is None:
        raise HTTPException(422, "发布日期必须包含时区")
    source = None
    if data.source_id:
        source = get(db, Source, data.source_id)
        if source.deleted_at or source.status != "approved":
            raise HTTPException(409, "只能向已批准且未删除的来源补录内容")
    else:
        for cand in db.scalars(select(Source).where(Source.status == "approved", Source.deleted_at.is_(None))):
            prefix = cand.url.rstrip("/") + "/"
            if url == cand.url or url.startswith(prefix):
                source = cand
                break

    raw_text = data.raw_text.strip()
    if len(raw_text) < 30:
        raise HTTPException(422, "正文内容至少需要 30 个字符")
    pub_date = data.published_date or (data.published_at.date().isoformat() if data.published_at else None)
    key = fingerprint(url)
    existing = db.scalar(select(Item).where(Item.dedupe_key == key))
    created = False
    if existing:
        row = existing
        if not row.deleted_at and not row.manually_edited and not row.raw_text:
            row.title = data.title.strip()[:1000]
            row.raw_text = raw_text
            row.content_hash = fingerprint(raw_text)
            row.published_at = row.published_at or data.published_at
            row.published_date = row.published_date or pub_date
            if source and not row.source_id:
                row.source_id = source.id
            row.processing_error = None
            row.fetch_attempts = 0
            db.flush()
            audit(db, "item.ingest_fill", row)
    else:
        row = Item(
            url=url,
            dedupe_key=key,
            source_id=source.id if source else None,
            title=data.title.strip()[:1000],
            published_at=data.published_at,
            published_date=pub_date,
            raw_text=raw_text,
            content_hash=fingerprint(raw_text),
            status="needs_verification",
            verification="unverified",
        )
        db.add(row)
        db.flush()
        audit(db, "item.ingest", row)
        created = True

    if source is not None:
        source.last_success_at = now()
        source.last_error = None

    run_data = None
    if data.analyze and not row.deleted_at and not row.manually_edited and row.status == "needs_verification":
        cfg = get(db, Settings, 1).data
        if cfg.get("budget_confirmed"):
            sched_key = f"ingest:{row.id}:{row.version}"
            run_row = db.scalar(select(Run).where(Run.schedule_key == sched_key))
            if not run_row:
                run_row = Run(kind="import", requested_by=p.actor, params={"item_id": row.id}, schedule_key=sched_key)
                db.add(run_row)
                db.flush()
                audit(db, "run.create", run_row)
            run_data = serialize(run_row)

    db.flush()
    return {"item": serialize(row), "created": created, "run": run_data}


def mark_source_checked(db, id: str, note: str = ""):
    require_write()
    row = get(db, Source, id)
    if row.deleted_at or row.status != "approved":
        raise HTTPException(409, "仅可记录已批准且未删除来源的巡检状态")
    if row.mode != "manual":
        raise HTTPException(409, "仅手动/外部补录来源支持手动标记巡检时间")
    row.last_success_at = now()
    row.last_error = None
    db.flush()
    snapshot = serialize(row)
    if note.strip():
        snapshot["check_note"] = note.strip()[:500]
    db.add(Audit(actor=principal().actor, action="source.checked", entity_id=str(row.id), snapshot=snapshot))
    return serialize(row)


def settings(db):
    principal()
    row = get(db, Settings, 1)
    return {"version": row.version, **DEFAULTS, **row.data, "timezone": "Asia/Shanghai", "capabilities": {
        "model": bool(config().model_api_key and config().model_name),
        "search": bool(config().brave_api_key),
        "approver_email": config().approver_email,
    }}


def update_settings(db, data: SettingsInput):
    require_human()
    row = db.scalar(select(Settings).where(Settings.id == 1).with_for_update())
    expect(row, data.version)
    values = data.model_dump(exclude={"version"})
    if any(day < 0 or day > 6 for day in values["collection_weekdays"]):
        raise HTTPException(422, "工作日必须为 0–6")
    if any(not q.strip() or len(q) > 500 for q in values["discovery_queries"]):
        raise HTTPException(422, "搜索词不能为空且最多500字符")
    if (values["budget_confirmed"] != row.data.get("budget_confirmed")
            or values["daily_budget_usd"] != row.data.get("daily_budget_usd")
            or values["budget_limit_enabled"] != row.data.get("budget_limit_enabled", True)):
        require_approver()
    if values["budget_confirmed"]:
        if values["budget_limit_enabled"] and values["daily_budget_usd"] is None:
            raise HTTPException(422, "启用日额度限制时必须填写每日额度")
        reconcile_pricing(db)
        if values["budget_limit_enabled"] and db.scalar(select(func.count()).select_from(Usage).where(Usage.estimated_usd.is_(None))):
            raise HTTPException(409, "仍有未定价调用，请先配置供应商单价再确认预算")
        required_trials = ["model"] + (["search"] if values["discovery_enabled"] else [])
        for kind in required_trials:
            if db.scalar(select(func.count()).select_from(Usage).where(Usage.kind == kind, Usage.state == "succeeded")) == 0:
                raise HTTPException(409, "请先完成所启用服务的成本试运行")
    if values["collection_enabled"] or values["discovery_enabled"] or values["briefing_enabled"]:
        c = config()
        if not values["budget_confirmed"]:
            raise HTTPException(409, "预算确认前不能开启定时任务")
        if not c.model_api_key or not c.model_name:
            raise HTTPException(409, "请先配置模型和计价")
        if values["budget_limit_enabled"] and (c.model_input_usd_per_million is None or c.model_output_usd_per_million is None):
            raise HTTPException(409, "请先配置模型和计价")
        if values["discovery_enabled"] and (not c.brave_api_key or (values["budget_limit_enabled"] and c.search_usd_per_query is None)):
            raise HTTPException(409, "请先配置搜索服务和计价")
    row.data, row.version = values, row.version + 1
    db.flush()
    audit(db, "settings.update", row)
    return settings(db)


def reconcile_pricing(db):
    """Apply explicitly configured rates to unpriced pilot usage, retaining the basis."""
    c = config()
    for row in db.scalars(select(Usage).where(Usage.estimated_usd.is_(None)).with_for_update()):
        if row.kind == "model" and row.model == c.model_name and c.model_input_usd_per_million is not None and c.model_output_usd_per_million is not None:
            basis = row.pricing_basis
            inp = row.input_tokens if row.input_tokens is not None else basis.get("input_token_bound")
            out = row.output_tokens if row.output_tokens is not None else basis.get("output_token_bound")
            if inp is None or out is None:
                continue
            row.estimated_usd = (inp * c.model_input_usd_per_million + out * c.model_output_usd_per_million) / 1_000_000
            row.pricing_basis = {**basis, "input_usd_per_million":c.model_input_usd_per_million,
                "output_usd_per_million":c.model_output_usd_per_million, "priced_after_pilot":True}
            if row.state == "succeeded_unpriced":
                row.state = "succeeded"
        elif row.kind == "search" and c.search_usd_per_query is not None:
            row.estimated_usd = c.search_usd_per_query
            row.pricing_basis = {"usd_per_query": c.search_usd_per_query, "priced_after_pilot":True}
        else:
            continue
        db.flush()
        audit(db, "usage.price", row)


def enqueue(db, data: RunInput):
    p = require_write()
    cfg = get(db, Settings, 1).data
    if not cfg["budget_confirmed"] and data.kind not in {"pilot", "import", "discovery"}:
        raise HTTPException(409, "请先完成5条内容的成本试运行")
    if not cfg["budget_confirmed"]:
        require_approver()
    if data.kind == "pilot":
        require_approver()
    url = canonical_url(data.url) if data.url else None
    if data.kind == "import" and not url:
        raise HTTPException(422, "补录链接不能为空")
    if url:
        validate_public_url(url)
    item_ids = None
    if data.kind == "article":
        if not data.item_ids:
            raise HTTPException(422, "请至少选择一条已有选题进行 AI 成文")
        existing_ids = set(db.scalars(select(Item.id).where(Item.id.in_(data.item_ids), Item.deleted_at.is_(None))))
        item_ids = [i for i in dict.fromkeys(data.item_ids) if i in existing_ids]
        if not item_ids:
            raise HTTPException(404, "未找到可用于成文的选题记录")
    key = f"manual:{p.credential_id}:{data.idempotency_key}"
    existing = db.scalar(select(Run).where(Run.schedule_key == key))
    if existing:
        return serialize(existing)
    params = {"url": url, "limit": min(data.limit or 5, 5) if data.kind == "pilot" else data.limit}
    if data.kind == "article":
        params.update({
            "item_ids": item_ids,
            "title": data.title,
            "category": data.category,
            "auto_publish": bool(data.auto_publish) if p.kind == "session" else False,
        })
    row = Run(kind=data.kind, requested_by=p.actor, params=params, schedule_key=key)
    db.add(row)
    db.flush()
    audit(db, "run.create", row)
    return serialize(row)


def stats(db):
    principal()
    totals = {"items": db.scalar(select(func.count()).select_from(Item).where(Item.deleted_at.is_(None))),
              "pending_sources": db.scalar(select(func.count()).select_from(Source).where(Source.status == "proposed", Source.deleted_at.is_(None))),
              "approved_sources": db.scalar(select(func.count()).select_from(Source).where(Source.status == "approved", Source.deleted_at.is_(None)))}
    totals["by_status"] = dict(db.execute(select(Item.status, func.count()).where(Item.deleted_at.is_(None)).group_by(Item.status)).all())
    totals["by_category"] = {k or "uncategorized": v for k, v in db.execute(select(Item.category, func.count()).where(Item.deleted_at.is_(None)).group_by(Item.category)).all()}
    totals["estimated_usd"] = db.scalar(select(func.coalesce(func.sum(Usage.estimated_usd), 0)))
    totals["unpriced_calls"] = db.scalar(select(func.count()).select_from(Usage).where(Usage.estimated_usd.is_(None)))
    totals["trial_calls"] = dict(db.execute(select(Usage.kind, func.count()).group_by(Usage.kind)).all())
    totals["trial_remaining"] = {kind:max(0,5-totals["trial_calls"].get(kind,0)) for kind in ("model","search")}
    totals["published_posts"] = db.scalar(select(func.count()).select_from(BlogPost).where(BlogPost.status == "published", BlogPost.deleted_at.is_(None)))
    totals["draft_posts"] = db.scalar(select(func.count()).select_from(BlogPost).where(BlogPost.status == "draft", BlogPost.deleted_at.is_(None)))
    return totals


def list_posts(db, status=None, category=None, q="", deleted=False, limit=50, offset=0):
    principal()
    query = select(BlogPost).where(BlogPost.deleted_at.is_not(None) if deleted else BlogPost.deleted_at.is_(None))
    if status:
        query = query.where(BlogPost.status == status)
    if category:
        query = query.where(BlogPost.category == category)
    if q:
        pattern = "%" + q.replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.where(or_(BlogPost.title.ilike(pattern), BlogPost.title_en.ilike(pattern), BlogPost.excerpt.ilike(pattern)))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(BlogPost.featured.desc(), BlogPost.published_at.desc().nullslast(), BlogPost.updated_at.desc()).limit(min(max(limit, 1), 100)).offset(max(offset, 0)))
    return {"total": total, "posts": [serialize(p) for p in rows]}


def create_post(db, data: PostInput):
    require_write()
    row = BlogPost(**data.model_dump(), status="draft")
    db.add(row)
    db.flush()
    audit(db, "post.create", row)
    return serialize(row)


READER_VISIBLE_POST_FIELDS = {"slug", "title", "title_en", "excerpt", "excerpt_en", "content_md", "content_en_md",
                              "players", "tags", "author_name", "source_item_ids"}


def update_post(db, id, data: PostPatch):
    p = require_write()
    row = get(db, BlogPost, id)
    expect(row, data.version)
    if p.kind != "session" and row.status == "published":
        raise HTTPException(403, "已发布文章需由人工在控制面板编辑或先取消发布")
    values = data.model_dump(exclude_unset=True, exclude={"version"})
    content_changed = False
    urls_before = indexnow.public_urls(row)
    for key, value in values.items():
        if value is None:
            raise HTTPException(422, f"{key} 不能设为空")
        if key in READER_VISIBLE_POST_FIELDS and getattr(row, key) != value:
            content_changed = True
        setattr(row, key, value)
    if content_changed and row.published_at:
        # Also while withdrawn: the next publication must not show the text as unchanged since the first one.
        row.content_updated_at = now()
    db.flush()
    audit(db, "post.update", row)
    if content_changed:
        # Old URLs too: a changed slug or a removed edition now answers 404 and should be re-crawled.
        indexnow.queue_urls(db, urls_before + indexnow.public_urls(row))
    return serialize(row)


def decide_post(db, id, decision, version):
    p = require_human()
    row = get(db, BlogPost, id)
    expect(row, version)
    if row.deleted_at:
        raise HTTPException(409, "请先恢复已删除的文章")
    urls_before = indexnow.public_urls(row)
    if decision == "publish":
        if not row.title.strip() or not row.content_md.strip():
            raise HTTPException(422, "发布文章需要填写标题与正文")
        row.status = "published"
        row.published_at = row.published_at or now()
        row.content_updated_at = row.content_updated_at or row.published_at
        row.published_by = p.email
    elif decision == "unpublish":
        row.status = "draft"
    elif decision == "archive":
        row.status = "archived"
    else:
        raise HTTPException(422, "未知文章操作")
    db.flush()
    audit(db, f"post.{decision}", row)
    indexnow.queue_urls(db, urls_before + indexnow.public_urls(row))
    return serialize(row)


def draft_from_items(db, data: DraftFromItemsInput):
    require_write()
    items = list(db.scalars(select(Item).where(Item.id.in_(data.item_ids), Item.deleted_at.is_(None))))
    if not items:
        raise HTTPException(404, "未找到可用的选题条目")
    by_id = {item.id: item for item in items}
    ordered = [by_id[i] for i in data.item_ids if i in by_id]
    players, tags = [], []
    zh_sections, en_sections = [], []
    for idx, item in enumerate(ordered, 1):
        for pl in (item.players or []):
            if pl not in players:
                players.append(pl)
        for tg in (item.tags or []):
            if tg not in tags:
                tags.append(tg)
        date_str = item.published_date or (item.published_at.strftime("%Y-%m-%d") if item.published_at else item.collected_at.strftime("%Y-%m-%d"))
        zh_sections.append(
            f"### {idx}. {item.title}\n\n"
            f"- **时间**：{date_str} · **分类**：{item.category or '未分类'}" + (f" · **成熟度**：{item.maturity}" if item.maturity else "") + "\n"
            f"- **原文链接**：[{item.url}]({item.url})\n\n"
            f"{item.summary_zh or item.summary_en or '待补充摘要'}\n\n"
            + (f"> **选题判断**：{item.angle_zh}\n\n" if item.angle_zh else "")
            + (f"> **原文证据**：{item.evidence}\n" if item.evidence else "")
        )
        if not english_copy(item.summary_en):
            continue
        heading = english_copy(item.title) or urlsplit(item.url).hostname or "Source"
        en_sections.append(
            f"### {idx}. {heading}\n\n"
            f"- **Date**: {date_str} · **Category**: {item.category or 'uncategorized'}" + (f" · **Maturity**: {item.maturity}" if item.maturity else "") + "\n"
            f"- **Source**: [{item.url}]({item.url})\n\n"
            f"{item.summary_en}\n\n"
            + (f"> **Editorial Angle**: {item.angle_en}\n\n" if english_copy(item.angle_en) else "")
            + (f"> **Original quotation**: {item.evidence}\n" if item.evidence else "")
        )
    slug = data.slug or f"briefing-{now().strftime('%Y%m%d-%H%M%S')}"
    title = data.title or (ordered[0].title if len(ordered) == 1 else f"智能体广告观察：{ordered[0].title[:42]}等 {len(ordered)} 项动态")
    title_en = f"Agentic Ads Briefing: {len(ordered)} Grounded Signals"
    if len(ordered) == 1:
        title_en = english_copy(ordered[0].title) or english_copy(ordered[0].summary_en)[:120]
    excerpt = ordered[0].summary_zh[:220] if ordered[0].summary_zh else title
    excerpt_en = ordered[0].summary_en[:220] if ordered[0].summary_en else title_en
    content_md = f"## 核心观察\n\n本篇草稿整理自 {len(ordered)} 条经核验的行业动态，保留原文依据与 FeedMob 观察视角，供人工审阅润色后发布。\n\n" + "\n".join(zh_sections)
    content_en_md = f"## Key Takeaways\n\nThis draft synthesizes {len(ordered)} source-grounded signals with direct links and verbatim evidence for editorial review.\n\n" + "\n".join(en_sections)
    if len(en_sections) != len(ordered):
        # Let editors add a complete translation before advertising an English edition.
        title_en = excerpt_en = content_en_md = ""
    post = BlogPost(
        slug=slug, title=title, title_en=title_en, excerpt=excerpt, excerpt_en=excerpt_en,
        content_md=content_md, content_en_md=content_en_md, category=data.category,
        players=players[:30], tags=tags[:20], source_item_ids=[i.id for i in ordered],
        reading_minutes=max(2, len(ordered) * 2), status="draft",
    )
    db.add(post)
    db.flush()
    audit(db, "post.draft_from_items", post)
    return serialize(post)


def _public_signal(item: Item, source_map: dict[str, Source]):
    src = source_map.get(item.source_id) if item.source_id else None
    return {
        "id": item.id,
        "title": item.title,
        "url": item.url,
        "published_at": item.published_at.isoformat() if item.published_at else None,
        "published_date": item.published_date,
        "collected_at": item.collected_at.isoformat() if item.collected_at else None,
        "summary_zh": item.summary_zh,
        "summary_en": item.summary_en,
        "display_summary_en": english_copy(item.summary_en),
        "angle_zh": item.angle_zh,
        "angle_en": item.angle_en,
        "category": item.category,
        "players": item.players or [],
        "maturity": item.maturity,
        "tags": item.tags or [],
        "verification": item.verification,
        "evidence": item.evidence,
        "source_name": src.name if src else "Editorial Research",
        "source_channel": src.channel if src else "official",
    }


def _public_post(post: BlogPost, include_body: bool = False):
    data = {
        "id": post.id,
        "slug": post.slug,
        "title": post.title,
        "title_en": post.title_en,
        "display_title_en": edition_title(post, "en"),
        "display_excerpt_en": edition_excerpt(post, "en"),
        "edition_urls": article_urls(post),
        "excerpt": post.excerpt,
        "excerpt_en": post.excerpt_en,
        "category": post.category,
        "players": post.players or [],
        "tags": post.tags or [],
        "source_item_ids": post.source_item_ids or [],
        "author_name": post.author_name,
        "reading_minutes": post.reading_minutes,
        "featured": post.featured,
        "published_at": post.published_at.isoformat() if post.published_at else None,
        "updated_at": post.updated_at.isoformat() if post.updated_at else None,
    }
    if include_body:
        data["content_md"] = post.content_md
        data["content_en_md"] = english_markdown(post.content_en_md)
    return data


def _source_map(db):
    return {s.id: s for s in db.scalars(select(Source))}


PUBLIC_POST_ORDER = (BlogPost.featured.desc(), BlogPost.published_at.desc().nullslast(), BlogPost.created_at.desc())


def published_posts_query():
    return select(BlogPost).where(BlogPost.status == "published", BlogPost.deleted_at.is_(None))


def recent_public_posts(db, limit):
    query = published_posts_query().order_by(*PUBLIC_POST_ORDER).limit(limit)
    return db.scalars(query.execution_options(yield_per=24))


RELATED_COLUMNS = (BlogPost.id, BlogPost.slug, BlogPost.title, BlogPost.title_en, BlogPost.excerpt_en,
                   BlogPost.tags, BlogPost.players, BlogPost.category, BlogPost.author_name,
                   BlogPost.published_at, BlogPost.updated_at, BlogPost.version)


def related_public_posts(db, post, lang, limit=4, chunk=8):
    """Related articles for the article page, without reading every article body.

    Ranking only needs titles, tags, players, category and dates. Bodies (which decide whether an edition in
    this language exists) are read for a few of the best-ranked candidates at a time, until enough are found.
    """
    candidates = db.scalars(published_posts_query().options(load_only(*RELATED_COLUMNS)).where(BlogPost.id != post.id))
    ranked = blog_render.rank_related(post, candidates)
    pairs = []
    for start in range(0, len(ranked), chunk):
        batch = ranked[start:start + chunk]
        bodies = {row.id: row for row in db.execute(
            select(BlogPost.id, BlogPost.content_md, BlogPost.content_en_md).where(BlogPost.id.in_([r.id for r in batch])))}
        for other in batch:
            body = bodies[other.id]
            url = article_urls(SimpleNamespace(slug=other.slug, content_md=body.content_md,
                                               content_en_md=body.content_en_md)).get(lang)
            if url:
                pairs.append((other, url))
        if len(pairs) >= limit:
            break
    return blog_render.related_cards(pairs[:limit], lang)


def public_posts(db, category=None, q="", limit=20, offset=0):
    query = published_posts_query()
    if category:
        query = query.where(BlogPost.category == category)
    if q:
        pattern = "%" + q.replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.where(or_(BlogPost.title.ilike(pattern), BlogPost.title_en.ilike(pattern), BlogPost.excerpt.ilike(pattern), BlogPost.excerpt_en.ilike(pattern)))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(*PUBLIC_POST_ORDER).limit(min(max(limit, 1), 50)).offset(max(offset, 0)))
    return {"total": total, "posts": [_public_post(p) for p in rows]}


def find_public_post(db, slug_or_id):
    return db.scalar(published_posts_query().where(or_(BlogPost.slug == slug_or_id, BlogPost.id == slug_or_id)))


def public_post_references(db, post):
    if not post.source_item_ids:
        return []
    items = {item.id: item for item in db.scalars(select(Item).where(
        Item.id.in_(post.source_item_ids),
        Item.deleted_at.is_(None),
        Item.status != "dismissed",
    ))}
    source_ids = {item.source_id for item in items.values() if item.source_id}
    sources = {source.id: source for source in db.scalars(select(Source).where(Source.id.in_(source_ids)))}
    return [_public_signal(items[item_id], sources) for item_id in post.source_item_ids if item_id in items]


def public_post_detail(db, slug_or_id: str):
    post = find_public_post(db, slug_or_id)
    if post is None:
        raise HTTPException(404, "文章不存在或尚未发布")
    return {**_public_post(post, include_body=True), "cited_signals": public_post_references(db, post)}


def public_signals(db, q="", category=None, maturity=None, player=None, channel=None, limit=30, offset=0):
    smap = _source_map(db)
    query = select(Item).where(Item.status == "candidate", Item.deleted_at.is_(None))
    if category:
        query = query.where(Item.category == category)
    if maturity:
        query = query.where(Item.maturity == maturity)
    if q:
        pattern = "%" + q.replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.where(or_(Item.title.ilike(pattern), Item.summary_zh.ilike(pattern), Item.summary_en.ilike(pattern), Item.angle_zh.ilike(pattern)))
    rows = list(db.scalars(query.order_by(func.coalesce(Item.published_at, Item.collected_at).desc())))
    if player:
        needle = player.casefold()
        rows = [r for r in rows if any(needle in str(p).casefold() for p in (r.players or []))]
    if channel:
        ch = channel.casefold()
        rows = [r for r in rows if ((smap.get(r.source_id).channel if r.source_id in smap else "official").casefold() == ch)]
    total = len(rows)
    page = rows[max(offset, 0): max(offset, 0) + min(max(limit, 1), 100)]
    return {"total": total, "signals": [_public_signal(r, smap) for r in page]}


def public_sources(db):
    rows = db.scalars(select(Source).where(Source.status == "approved", Source.deleted_at.is_(None)).order_by(Source.channel.asc(), Source.name.asc()))
    stats = _source_item_stats(db)
    result = []
    for s in rows:
        last_at, cnt = stats.get(s.id, (None, 0))
        result.append({
            "id": s.id,
            "name": s.name,
            "url": s.url,
            "mode": s.mode,
            "channel": s.channel,
            "last_success_at": s.last_success_at.isoformat() if s.last_success_at else None,
            "last_item_at": last_at.isoformat() if last_at else None,
            "item_count": cnt,
        })
    return result


def public_overview(db):
    posts = list(db.scalars(published_posts_query()
                            .order_by(*PUBLIC_POST_ORDER)))
    published = [p.published_at for p in posts if p.published_at]
    last_updated = max(published).isoformat() if published else None
    return {
        "stats": {
            "published_posts": len(posts),
            "last_updated_at": last_updated,
        },
        "posts": [_public_post(p) for p in posts],
    }
