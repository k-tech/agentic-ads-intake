import asyncio
import signal
from zoneinfo import ZoneInfo
from sqlalchemy import select, text
from app.models import engine, Session, Settings, Run, now
from app import performance
from app.config import config
from app.pipeline import execute_run


def add_scheduled(db, kind, local, slot=""):
    key = f"schedule:{kind}:{local.date()}{slot}"
    if not db.scalar(select(Run.id).where(Run.schedule_key == key)):
        db.add(Run(kind=kind, requested_by="scheduler", schedule_key=key, params={}))


def schedule():
    local = now().astimezone(ZoneInfo("Asia/Shanghai"))
    with Session.begin() as db:
        cfg = db.get(Settings, 1).data
        # No model calls, so article performance does not wait for the model budget.
        if performance.enabled() and local.hour >= 9:
            add_scheduled(db, "performance", local)
        # Public pages only, no model and no paid service: four times a day, so that "today" stays current.
        if config().rivals_enabled:
            add_scheduled(db, "rivals", local, f":{local.hour // 6}")
        if not cfg["budget_confirmed"]:
            return
        jobs = []
        if cfg["collection_enabled"] and local.weekday() in cfg["collection_weekdays"] and (local.hour, local.minute) >= (cfg["collection_hour"], cfg["collection_minute"]):
            jobs.append("collection")
        frequency = cfg.get("discovery_frequency", "weekly")
        discovery_day = frequency == "daily" or (frequency == "weekdays" and local.weekday() < 5) or (frequency == "weekly" and local.weekday() == cfg["discovery_weekday"])
        if cfg["discovery_enabled"] and discovery_day and (local.hour, local.minute) >= (cfg["discovery_hour"], cfg.get("discovery_minute", 0)):
            jobs.append("discovery")
        if cfg.get("briefing_enabled", False) and (local.hour, local.minute) >= (cfg.get("briefing_hour", 10), cfg.get("briefing_minute", 0)):
            jobs.append("briefing")
        for kind in jobs:
            add_scheduled(db, kind, local)


def recover():
    with Session.begin() as db:
        for row in db.scalars(select(Run).where(Run.state == "running")):
            row.state, row.error = "queued", "进程重启后继续；已保留完成记录与费用预留"


async def main():
    # A dedicated connection holds the session lock across commits; another worker cannot
    # run a duplicate scheduler or recover a healthy worker's tasks.
    with engine.connect() as lock:
        if not lock.scalar(text("SELECT pg_try_advisory_lock(2993)")):
            raise RuntimeError("已有 Worker 运行")
        lock.commit()
        recover()
        stop = asyncio.Event()
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, stop.set)
        while not stop.is_set():
            lock.execute(text("SELECT 1"))
            lock.commit()
            schedule()
            with Session.begin() as db:
                run = db.scalar(select(Run).where(Run.state == "queued").order_by(Run.created_at).with_for_update(skip_locked=True))
                run_id = run.id if run else None
                if run:
                    run.state, run.heartbeat_at = "running", now()
            if run_id:
                await execute_run(run_id)
            else:
                try:
                    await asyncio.wait_for(stop.wait(), timeout=30)
                except TimeoutError:
                    pass


if __name__ == "__main__":
    asyncio.run(main())
