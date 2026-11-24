"""Import observed public evidence as unreviewed leads; never as published candidates."""
import json
from datetime import date
from pathlib import Path
from app.models import Session, Audit, serialize
from app.pipeline import add_line


def main():
    path = Path(__file__).resolve().parents[1] / "research" / "verification.json"
    data = json.loads(path.read_text())
    added = 0
    with Session.begin() as db:
        for section in ("seed_verifications", "recent_updates"):
            for entry in data[section]:
                urls = entry.get("official_urls", [])
                if not urls:
                    continue
                claim = entry.get("original_claim") or entry.get("title") or entry.get("summary_zh", "研究线索")[:150]
                title = f"原主张（{entry['verdict']}）：{claim}" if section == "seed_verifications" else claim.replace("新增候选：", "研究线索：")
                row, fresh = add_line(db, urls[0], title=title)
                if not fresh:
                    continue
                row.summary_zh = entry.get("summary_zh", "")
                row.angle_zh = entry.get("differences", "")
                row.verification = "research_observation"
                row.status = "needs_verification"
                try:
                    row.published_date = date.fromisoformat(entry.get("published_at", "")).isoformat()
                except (ValueError, TypeError):
                    pass
                # Research dates can be a date, relative text or a last-updated date.
                # Preserve the observed wording in audit, never silently invent a publication timestamp.
                category = entry.get("category", "")
                row.category = {"平台动态":"platform", "协议标准":"protocol", "买卖方Agent":"buy_sell_agent", "买卖方 Agent":"buy_sell_agent", "MCP工具":"mcp_tools", "MCP 工具":"mcp_tools", "市场地图":"market_map"}.get(category)
                row.processing_error = "公开资料初核，待双语整理；核验结论与限制见修改记录。"
                db.flush()
                db.add(Audit(actor="research-import", action="research.observe", entity_id=row.id,
                             snapshot={"record": serialize(row), "research": entry}))
                added += 1
    print(f"Imported {added} unreviewed leads; no sources approved or schedules enabled.")


if __name__ == "__main__":
    main()
