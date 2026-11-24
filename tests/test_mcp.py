import asyncio
import os
import subprocess
import sys
import time
import httpx
import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from sqlalchemy import select
from app.models import Session, Credential, Source
from app.auth import issue


async def test_remote_mcp_authenticated_crud_and_shared_permissions(api_headers):
    server=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8001','--no-access-log'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=os.environ.copy())
    try:
        async with httpx.AsyncClient(trust_env=False) as probe:
            for _ in range(80):
                try:
                    if (await probe.get('http://localhost:8001/health')).status_code==200:break
                except httpx.ConnectError:pass
                await asyncio.sleep(.1)
            else:raise AssertionError('MCP test server failed to start')
        async with httpx2.AsyncClient(headers=api_headers,trust_env=False) as http:
            async with streamable_http_client('http://localhost:8001/mcp',http_client=http) as streams:
                async with ClientSession(*streams) as client:
                    await client.initialize()
                    tools=await client.list_tools()
                    names={t.name for t in tools.tools}
                    assert {'search_items','get_stats','propose_source','update_item','archive_record'} <= names
                    assert not any('approve' in name for name in names)
                    result=await client.call_tool('get_stats',{})
                    assert not result.is_error, result
                    assert result.structured_content['items']==0
                    proposed=await client.call_tool('propose_source',{'name':'Transport test source','url':'https://8.8.8.8/feed','mode':'rss'})
                    assert not proposed.is_error,proposed
                    s=proposed.structured_content
                    assert s['status']=='proposed'
                    archived=await client.call_tool('archive_record',{'entity':'source','id':s['id'],'version':s['version']})
                    assert not archived.is_error and archived.structured_content['deleted_at']
                    restored=await client.call_tool('archive_record',{'entity':'source','id':s['id'],'version':archived.structured_content['version'],'restore':True})
                    assert not restored.is_error and restored.structured_content['status']=='proposed'
                    denied=await client.call_tool('create_run',{'kind':'pilot','idempotency_key':'attempted-pilot'})
                    assert denied.is_error
                    stale=await client.call_tool('update_source',{'id':s['id'],'version':1,'changes':{'name':'stale edit'}})
                    assert stale.is_error
        with Session() as db:
            assert db.scalar(select(Source)).status=='proposed'
    finally:
        server.terminate()
        server.wait(timeout=10)
