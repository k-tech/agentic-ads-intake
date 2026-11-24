"""Verify the deployed HTTPS MCP route using an expiring, revoked-after-test read key."""
import asyncio
import httpx
import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from app.config import config
from app.models import Session,Credential,Audit,serialize
from app.auth import issue


async def main():
    with Session.begin() as db:
        row,token=issue(db,'acceptance@feedmob.com','https-smoke','api',scope='read',hours=1)
        key_id=row.id
    try:
        async with httpx.AsyncClient(trust_env=False) as client:
            health=await client.get(config().public_url+'/health')
            denied=await client.get(config().public_url+'/api/v1/items')
            assert health.status_code==200 and denied.status_code==401
        async with httpx2.AsyncClient(headers={'Authorization':'Bearer '+token},trust_env=False) as http:
            async with streamable_http_client(config().public_url+'/mcp',http_client=http) as streams:
                async with ClientSession(*streams) as client:
                    await client.initialize()
                    result=await client.call_tool('get_stats',{})
                    assert not result.is_error
                    print({'https':'verified','anonymous_api':denied.status_code,'stats':result.structured_content})
    finally:
        with Session.begin() as db:
            row=db.get(Credential,key_id);row.revoked=True
            db.add(Audit(actor='acceptance',action='credential.https-smoke-revoke',entity_id=row.id,snapshot=serialize(row)))


if __name__=='__main__':asyncio.run(main())
