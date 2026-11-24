import json
from datetime import datetime, timezone
from urllib.parse import urlsplit
from fastapi import HTTPException
from sqlalchemy import select, func, or_
from app.auth import principal, require_write, require_human, issue
from app.config import config
from app.models import Source, Item, Run, Settings, Usage, Audit, Credential, serialize, now, DEFAULTS
from app.schemas import SourceInput, SourcePatch, ItemPatch, SettingsInput, RunInput
from app.fetch import canonical_url, validate_public_url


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


def list_sources(db, status=None, deleted=False):
    principal()
    q = select(Source).where(Source.deleted_at.is_not(None) if deleted else Source.deleted_at.is_(None))
    if status:
        q = q.where(Source.status == status)
    return [serialize(s) for s in db.scalars(q.order_by(Source.created_at.desc()))]


def propose_source(db, data: SourceInput):
    p = require_write()
    url = canonical_url(data.url)
    validate_public_url(url)
    existing = db.scalar(select(Source).where(Source.url == url))
    if existing:
        return serialize(existing)
    row = Source(**{**data.model_dump(), "url": url}, status="proposed", proposed_by=p.actor)
    db.add(row)
    db.flush()
    audit(db, "source.propose", row)
    return serialize(row)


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
    row.deleted_at = None if restore else now()
    if cls is Source and restore:
        row.status, row.approved_by, row.notified_at = "proposed", None, None
    db.flush()
    audit(db, f"{cls.__tablename__}.{'restore' if restore else 'delete'}", row)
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
    if values["budget_confirmed"] != row.data["budget_confirmed"] or values["daily_budget_usd"] != row.data["daily_budget_usd"]:
        require_approver()
    if values["budget_confirmed"]:
        if values["daily_budget_usd"] is None:
            raise HTTPException(422, "确认预算时必须填写每日额度")
        reconcile_pricing(db)
        if db.scalar(select(func.count()).select_from(Usage).where(Usage.estimated_usd.is_(None))):
            raise HTTPException(409, "仍有未定价调用，请先配置供应商单价再确认预算")
        required_trials = ["model"] + (["search"] if values["discovery_enabled"] else [])
        for kind in required_trials:
            if db.scalar(select(func.count()).select_from(Usage).where(Usage.kind == kind, Usage.state == "succeeded")) == 0:
                raise HTTPException(409, "请先完成所启用服务的成本试运行")
    if values["collection_enabled"] or values["discovery_enabled"]:
        c = config()
        if not values["budget_confirmed"]:
            raise HTTPException(409, "预算确认前不能开启定时任务")
        if not c.model_api_key or not c.model_name or c.model_input_usd_per_million is None or c.model_output_usd_per_million is None:
            raise HTTPException(409, "请先配置模型和计价")
        if values["discovery_enabled"] and (not c.brave_api_key or c.search_usd_per_query is None):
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
    key = f"manual:{p.credential_id}:{data.idempotency_key}"
    existing = db.scalar(select(Run).where(Run.schedule_key == key))
    if existing:
        return serialize(existing)
    row = Run(kind=data.kind, requested_by=p.actor, params={"url": url, "limit": min(data.limit or 5, 5) if data.kind == "pilot" else data.limit}, schedule_key=key)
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
    return totals
