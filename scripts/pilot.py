"""Bounded operator pilot using research URLs. Never approves continuous sources."""
import argparse
import asyncio
import json
from pathlib import Path
from sqlalchemy import select, func
from app.models import Session, Item, Run, Usage, Audit, serialize
from app.fetch import fetch_public, article_text, fingerprint
from app.pipeline import add_line


async def run(limit):
    research=json.loads((Path(__file__).resolve().parents[1]/'research/verification.json').read_text())
    entries=research['recent_updates']+research['seed_verifications']
    queued=[];checked=0
    for entry in entries:
        if len(queued)>=limit or checked>=12:break
        urls=entry.get('official_urls',[])
        if not urls or urls[0].lower().endswith('.pdf'):continue
        url=urls[0].replace('https://github.com/adcontextprotocol/adcp/blob/main/', 'https://raw.githubusercontent.com/adcontextprotocol/adcp/main/')
        with Session() as db:
            done=db.scalar(select(Item.id).where(Item.url==url,Item.status.in_(['candidate','dismissed'])))
            already=db.scalar(select(Run.id).where(Run.schedule_key=='five-item-pilot:'+fingerprint(url)))
            used=db.scalar(select(func.count()).select_from(Usage).where(Usage.kind=='model'))
        if done or already:continue
        if used+len(queued)>=5:break
        checked+=1
        try:
            document=await fetch_public(url)
            title,text,published_at,published_date=article_text(document)
        except Exception as exc:
            print(json.dumps({'url':url,'fetch':'failed','error_type':type(exc).__name__},ensure_ascii=False));continue
        with Session.begin() as db:
            item,_=add_line(db,url,title=title)
            if item.manually_edited or item.deleted_at:continue
            item.raw_text,item.content_hash,item.title=text,fingerprint(text),title
            item.published_at,item.published_date=published_at,published_date or item.published_date
            item.processing_error=None
            db.flush()
            job=Run(kind='import',requested_by='operator:five-item-pilot',params={'item_id':item.id},schedule_key='five-item-pilot:'+fingerprint(url))
            db.add(job);db.flush()
            db.add(Audit(actor='operator:five-item-pilot',action='pilot.queue',entity_id=job.id,snapshot=serialize(job)))
            queued.append(job.id)
            print(json.dumps({'run_id':job.id,'item_id':item.id,'title':title,'text_characters':len(text)},ensure_ascii=False))
    print(json.dumps({'queued':len(queued),'max_lifetime_model_calls':5,'continuous_sources_approved':0}))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--limit',type=int,choices=range(1,6),default=1)
    args=parser.parse_args();asyncio.run(run(args.limit))
