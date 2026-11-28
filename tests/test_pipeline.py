import json
from datetime import datetime, timezone
import pytest
import httpx
from sqlalchemy import select, func
from app.models import Session, Source, Item, Run, Settings, Usage
from app.schemas import Analysis
from app import pipeline
from app.fetch import Fetched, FetchError, canonical_url, validate_public_url
from app.config import config
from app.worker import recover, schedule

TEXT='An advertising agent uses MCP to support CTV performance workflows. This beta product supports campaign diagnostics with human oversight. '


def analysis():
    return Analysis(relevant=True,summary_zh='厂商发布广告智能体测试能力。',summary_en='The vendor announced an advertising agent beta.',
        angle_zh='可关注CTV排障工作流。',angle_en='An editorial angle on CTV diagnostics.',category='buy_sell_agent',players=['Example'],
        maturity='beta',evidence='An advertising agent uses MCP to support CTV performance workflows.',tags=['CTV','performance'])


def source(status='approved',mode='rss'):
    with Session.begin() as db:
        s=Source(name='Example',url='https://example.com/feed',mode=mode,status=status,proposed_by='test',approved_by='kaz@feedmob.com' if status=='approved' else None)
        db.add(s);db.flush();return s.id


def task(kind='collection'):
    with Session.begin() as db:
        r=Run(kind=kind,requested_by='test',state='running',params={});db.add(r);db.flush();return r.id


@pytest.mark.parametrize('url',['http://127.0.0.1/a','http://169.254.169.254/latest','https://localhost/a','https://[::1]/a','http://10.1.1.1/a'])
def test_ssrf_blocks_private_destinations(url):
    with pytest.raises(FetchError):validate_public_url(url)


@pytest.mark.parametrize('url',['file:///etc/passwd','https://u:p@example.com','http://example.com:8080'])
def test_url_policy(url):
    with pytest.raises(FetchError):canonical_url(url)


def test_mixed_public_private_dns_is_rejected(monkeypatch):
    monkeypatch.setattr('app.fetch.socket.getaddrinfo',lambda *a,**k:[(2,1,6,'',('8.8.8.8',443)),(2,1,6,'',('127.0.0.1',443))])
    with pytest.raises(FetchError):validate_public_url('https://example.com')


async def test_unapproved_sources_are_not_fetched(monkeypatch):
    id=source('proposed')
    async def forbidden(*a):raise AssertionError('must not fetch')
    monkeypatch.setattr(pipeline,'fetch_public',forbidden)
    assert await pipeline.collect_source(id,5)==0


async def test_realistic_feed_to_candidate_is_idempotent(monkeypatch):
    id=source();calls=[]
    feed=b'<rss><channel><item><title>Agent beta</title><link>https://example.com/article</link></item></channel></rss>'
    async def fetch(url):
        return Fetched(url,feed if url.endswith('/feed') else f'<html><title>Agent beta</title><article>{TEXT}</article></html>'.encode(),'text/xml' if url.endswith('/feed') else 'text/html')
    async def model(*a):calls.append(1);return analysis()
    monkeypatch.setattr(pipeline,'fetch_public',fetch);monkeypatch.setattr(pipeline,'analyze',model)
    run=task();await pipeline.execute_run(run)
    second=task();await pipeline.execute_run(second)
    with Session() as db:
        items=list(db.scalars(select(Item)))
        assert len(items)==1 and items[0].status=='candidate' and items[0].verification=='machine_source_grounded'
        assert items[0].published_at is None and db.get(Run,run).state=='succeeded'
    assert len(calls)==1


async def test_edited_or_deleted_item_never_overwritten(monkeypatch):
    with Session.begin() as db:
        i,_=pipeline.add_line(db,'https://example.com/a');i.manually_edited=True;id=i.id
    async def forbidden(*a):raise AssertionError('edited item processed')
    monkeypatch.setattr(pipeline,'analyze',forbidden)
    assert await pipeline.process_item(task(),id)=='skipped'


async def test_concurrent_edit_during_model_is_preserved(monkeypatch):
    with Session.begin() as db:
        i,_=pipeline.add_line(db,'https://example.com/a',raw_text=TEXT);id=i.id
    async def model(*a):
        with Session.begin() as db:
            i=db.get(Item,id);i.summary_zh='人工正在修改';i.manually_edited=True
        return analysis()
    monkeypatch.setattr(pipeline,'analyze',model)
    assert await pipeline.process_item(task(),id)=='skipped_after_edit'
    with Session() as db:assert db.get(Item,id).summary_zh=='人工正在修改'


async def test_github_revision_changes_create_distinct_leads(monkeypatch):
    id=source(mode='github');version=['one']
    async def fetch(url):return Fetched(url,('<article>'+TEXT+version[0]+'</article>').encode(),'text/plain')
    monkeypatch.setattr(pipeline,'fetch_public',fetch)
    assert await pipeline.collect_source(id,5)==1
    assert await pipeline.collect_source(id,5)==0
    version[0]='two'
    assert await pipeline.collect_source(id,5)==1
    with Session() as db:assert db.scalar(select(func.count()).select_from(Item))==2


async def test_missing_model_preserves_lead_and_waits(monkeypatch):
    with Session.begin() as db:
        i,_=pipeline.add_line(db,'https://example.com/a',raw_text=TEXT);id=i.id
    r=task();await pipeline.execute_run(r)
    with Session() as db:
        assert db.get(Run,r).state=='waiting_budget'
        assert db.get(Item,id).raw_text==TEXT and db.get(Item,id).processing_attempts==0


async def test_source_failure_is_visible(monkeypatch):
    id=source()
    async def fail(*a):raise FetchError('来源返回 HTTP 403')
    monkeypatch.setattr(pipeline,'fetch_public',fail)
    await pipeline.collect_source(id,5)
    with Session() as db:assert '403' in db.get(Source,id).last_error


def configure_model(monkeypatch):
    for k,v in {'model_api_key':'test-secret','model_name':'test-model','model_input_usd_per_million':1.,'model_output_usd_per_million':2.}.items():monkeypatch.setattr(config(),k,v)


async def test_model_evidence_and_usage_validation(monkeypatch):
    configure_model(monkeypatch)
    async def handler(request):
        return httpx.Response(200,json={'choices':[{'message':{'content':analysis().model_dump_json()}}],
            'usage':{'prompt_tokens':100,'completion_tokens':80}})
    original=httpx.AsyncClient
    monkeypatch.setattr(pipeline.httpx,'AsyncClient',lambda **kw:original(transport=httpx.MockTransport(handler),**kw))
    result=await pipeline.analyze(task(),'Agent','https://example.com',TEXT)
    assert result.relevant
    with Session() as db:
        u=db.scalar(select(Usage));assert u.state=='succeeded' and u.input_tokens==100 and u.estimated_usd==pytest.approx(.00026)


async def test_hallucinated_quote_rejected_but_call_counted(monkeypatch):
    configure_model(monkeypatch)
    bad=analysis();bad.evidence='This exact evidence does not appear in the original text.'
    async def handler(request):return httpx.Response(200,json={'choices':[{'message':{'content':bad.model_dump_json()}}],'usage':{'prompt_tokens':100,'completion_tokens':80}})
    original=httpx.AsyncClient
    monkeypatch.setattr(pipeline.httpx,'AsyncClient',lambda **kw:original(transport=httpx.MockTransport(handler),**kw))
    with pytest.raises(ValueError,match='证据'):await pipeline.analyze(task(),'Agent','https://example.com',TEXT)
    with Session() as db:assert db.scalar(select(func.count()).select_from(Usage))==1


async def test_failed_call_keeps_reservation(monkeypatch):
    configure_model(monkeypatch)
    async def handler(request):return httpx.Response(500,json={'error':'secret response'})
    original=httpx.AsyncClient
    monkeypatch.setattr(pipeline.httpx,'AsyncClient',lambda **kw:original(transport=httpx.MockTransport(handler),**kw))
    with pytest.raises(httpx.HTTPStatusError):await pipeline.analyze(task(),'Agent','https://example.com',TEXT)
    with Session() as db:
        u=db.scalar(select(Usage));assert u.state=='uncertain' and u.estimated_usd==u.reserved_usd


def test_scheduler_disabled_then_runs_once_in_shanghai(monkeypatch):
    import app.worker as worker
    monkeypatch.setattr(worker,'now',lambda:datetime(2026,11,23,1,0,tzinfo=timezone.utc))
    schedule()
    with Session.begin() as db:
        assert db.scalar(select(func.count()).select_from(Run))==0
        s=db.get(Settings,1);s.data={**s.data,'budget_confirmed':True,'daily_budget_usd':1,'collection_enabled':True,'discovery_enabled':True}
    schedule();schedule()
    with Session() as db:assert db.scalar(select(func.count()).select_from(Run))==2


def test_recovery_preserves_completed_progress():
    id=task()
    with Session.begin() as db:db.get(Run,id).result={'candidate':2}
    recover()
    with Session() as db:
        r=db.get(Run,id);assert r.state=='queued' and r.result=={'candidate':2}


async def test_discovery_proposes_only_and_honors_search_cap(monkeypatch,public_dns):
    monkeypatch.setattr(config(),'brave_api_key','test-key');monkeypatch.setattr(config(),'search_usd_per_query',.005)
    requests=[]
    async def handler(request):
        requests.append(request)
        n=len(requests)
        return httpx.Response(200,json={'web':{'results':[{'url':f'https://source{n}.example/article','title':f'Source {n}','description':'official agent news'}]}})
    original=httpx.AsyncClient
    monkeypatch.setattr(pipeline.httpx,'AsyncClient',lambda **kw:original(transport=httpx.MockTransport(handler),**kw))
    result=await pipeline.discover(task('discovery'))
    assert len(requests)==5 and result=={'searches':5,'proposals':5}
    with Session() as db:assert all(s.status=='proposed' for s in db.scalars(select(Source)))


async def test_unpriced_pilot_records_tokens_without_inventing_cost(monkeypatch):
    configure_model(monkeypatch)
    monkeypatch.setattr(config(),'model_input_usd_per_million',None)
    monkeypatch.setattr(config(),'model_output_usd_per_million',None)
    async def handler(request):return httpx.Response(200,json={'choices':[{'message':{'content':analysis().model_dump_json()}}],'usage':{'prompt_tokens':100,'completion_tokens':80}})
    original=httpx.AsyncClient
    monkeypatch.setattr(pipeline.httpx,'AsyncClient',lambda **kw:original(transport=httpx.MockTransport(handler),**kw))
    await pipeline.analyze(task(),'Agent','https://example.com',TEXT)
    with Session() as db:
        u=db.scalar(select(Usage));assert u.state=='succeeded_unpriced' and u.estimated_usd is None and u.input_tokens==100


async def test_fetch_failures_stop_after_three_attempts(monkeypatch):
    with Session.begin() as db:
        i,_=pipeline.add_line(db,'https://example.com/fail');id=i.id
    calls=[]
    async def fail(*a):calls.append(1);raise FetchError('来源返回 HTTP 403')
    monkeypatch.setattr(pipeline,'fetch_public',fail)
    for _ in range(4):await pipeline.process_item(task(),id)
    assert len(calls)==3


async def test_redirect_to_private_network_is_blocked(monkeypatch):
    from app import fetch
    monkeypatch.setattr(fetch.socket,'getaddrinfo',lambda host,*a,**k:[(2,1,6,'',('127.0.0.1' if host=='localhost' else '8.8.8.8',443))])
    calls=[]
    async def handler(request):
        calls.append(request)
        assert str(request.url).startswith('https://8.8.8.8/')
        assert request.headers['host']=='example.com'
        assert request.extensions['sni_hostname']=='example.com'
        return httpx.Response(302,headers={'Location':'http://localhost/private'})
    original=httpx.AsyncClient
    monkeypatch.setattr(fetch.httpx,'AsyncClient',lambda **kw:original(transport=httpx.MockTransport(handler),**kw))
    with pytest.raises(FetchError):await fetch.fetch_public('https://example.com/article')
    assert len(calls)==1


def test_confirmed_budget_does_not_allow_unknown_prices():
    with Session.begin() as db:
        s=db.get(Settings,1);s.data={**s.data,'budget_confirmed':True,'daily_budget_usd':1}
    with pytest.raises(pipeline.BudgetWait):pipeline.reserve('run','model',None)


def test_source_context_keeps_agent_passages_after_financial_noise():
    text='Company financial results.\n'+('Revenue increased in every reporting unit.\n'*500)+'The agentic advertising workflow supports CTV buying.\nHuman approval remains required.'
    selected=pipeline.source_context(text,6000)
    assert len(selected)<=6000 and 'agentic advertising workflow' in selected and 'Human approval' in selected
    assert selected.count('Revenue increased')<5


def test_github_blob_and_raw_are_the_same_canonical_document():
    assert canonical_url('https://github.com/org/repo/blob/main/docs/news.mdx') == canonical_url('https://raw.githubusercontent.com/org/repo/main/docs/news.mdx')


def test_utf8_and_markdown_title_are_preserved():
    from app.fetch import article_text
    doc=Fetched('https://example.com/news.mdx',('---\ntitle: Release Notes\n---\n'+TEXT+'智能体广告研究。'*20).encode(),'text/plain')
    title,text,_,_=article_text(doc)
    assert title=='Release Notes' and '智能体广告研究' in text


def test_login_wall_is_not_misclassified_as_irrelevant_news():
    from app.fetch import article_text
    doc=Fetched('https://accounts.google.com/signin',('<title>Sign in</title><main>'+('Please sign in to continue. '*20)+'</main>').encode(),'text/html')
    with pytest.raises(FetchError,match='登录'):article_text(doc)


def test_discovery_frequency_can_change_from_weekly_to_daily(monkeypatch):
    import app.worker as worker
    monkeypatch.setattr(worker,'now',lambda:datetime(2026,11,27,1,0,tzinfo=timezone.utc))
    with Session.begin() as db:
        s=db.get(Settings,1);s.data={**s.data,'budget_confirmed':True,'daily_budget_usd':1,'discovery_enabled':True}
    schedule()
    with Session.begin() as db:
        assert db.scalar(select(func.count()).select_from(Run))==0
        s=db.get(Settings,1);s.data={**s.data,'discovery_frequency':'daily'}
    schedule();schedule()
    with Session() as db:assert db.scalar(select(func.count()).select_from(Run))==1


async def test_irrelevant_and_smart_quote_analysis(monkeypatch):
    configure_model(monkeypatch)
    irrelevant = analysis()
    irrelevant.relevant = False
    irrelevant.evidence = 'Paraphrased summary quote not verbatim in source text.'
    with Session.begin() as db:
        row, _ = pipeline.add_line(db, 'https://example.com/irrelevant', raw_text=TEXT)
        item_id = row.id
    async def handler_irrel(request):
        return httpx.Response(200, json={'choices': [{'message': {'content': irrelevant.model_dump_json()}}], 'usage': {'prompt_tokens': 50, 'completion_tokens': 40}})
    original = httpx.AsyncClient
    monkeypatch.setattr(pipeline.httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handler_irrel), **kw))
    assert await pipeline.process_item(task(), item_id) == 'dismissed'
    with Session() as db:
        it = db.get(Item, item_id)
        assert it.status == 'dismissed' and it.category == 'buy_sell_agent'

    smart_text = '“An advertising agent” uses MCP — to support CTV workflows.'
    smart = analysis()
    smart.evidence = '"An advertising agent" uses MCP - to support CTV workflows.'
    async def handler_smart(request):
        return httpx.Response(200, json={'choices': [{'message': {'content': smart.model_dump_json()}}], 'usage': {'prompt_tokens': 50, 'completion_tokens': 40}})
    monkeypatch.setattr(pipeline.httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handler_smart), **kw))
    res = await pipeline.analyze(task(), 'Smart Quote', 'https://example.com/smart', smart_text)
    assert res.relevant is True


def test_discovery_minute_precision_in_scheduler(monkeypatch):
    import app.worker as worker
    with Session.begin() as db:
        s = db.get(Settings, 1)
        s.data = {**s.data, 'budget_confirmed': True, 'daily_budget_usd': 1, 'discovery_enabled': True, 'discovery_frequency': 'daily', 'discovery_hour': 14, 'discovery_minute': 30}
    monkeypatch.setattr(worker, 'now', lambda: datetime(2026, 11, 27, 6, 20, tzinfo=timezone.utc))  # 14:20 BJT
    schedule()
    with Session() as db:
        assert db.scalar(select(func.count()).select_from(Run)) == 0
    monkeypatch.setattr(worker, 'now', lambda: datetime(2026, 11, 27, 6, 30, tzinfo=timezone.utc))  # 14:30 BJT
    schedule()
    with Session() as db:
        assert db.scalar(select(func.count()).select_from(Run)) == 1


def test_jsonld_fallback_extracts_body_and_date():
    from app.fetch import article_text
    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "datePublished": "2026-11-25T10:00:00Z",
        "articleBody": "FeedMob and partners launched an agentic advertising MCP workflow supporting CTV campaign pacing, bidding automation, and deterministic attribution across streaming publishers.",
    })
    html = f'<html><head><title>SPA News</title><script type="application/ld+json">{ld}</script></head><body><div id="root">Loading...</div></body></html>'
    title, text, published_at, published_date = article_text(Fetched('https://example.com/spa', html.encode(), 'text/html'))
    assert title == 'SPA News' and 'agentic advertising MCP workflow' in text and published_date == '2026-11-25' and published_at is not None


async def test_evidence_ellipsis_fuzzy_snap_and_json_sanitization(monkeypatch):
    configure_model(monkeypatch)
    # 1. Ellipsis-joined quote + extra keys + maturity alias ("GA" -> "available")
    payload = {
        "relevant": True,
        "summary_zh": "测试摘要",
        "summary_en": "Test summary",
        "angle_zh": "测试角度",
        "angle_en": "Test angle",
        "category": "buy_sell_agent",
        "players": ["VendorA", ""],
        "maturity": "GA",
        "evidence": "An advertising agent uses MCP ... campaign diagnostics with human oversight.",
        "tags": ["CTV"],
        "unexpected_extra_field": "should be stripped",
    }
    async def handler_ok(request):
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(payload)}}], 'usage': {'prompt_tokens': 50, 'completion_tokens': 40}})
    original = httpx.AsyncClient
    monkeypatch.setattr(pipeline.httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handler_ok), **kw))
    res = await pipeline.analyze(task(), 'Agent', 'https://example.com/a', TEXT)
    assert res.maturity == 'available' and res.players == ['VendorA']

    # 2. Minor paraphrase snaps back to verbatim source sentence
    paraphrased = {**payload, "maturity": "unknown", "evidence": "An advertising agent relies on MCP to support CTV performance workflows."}
    async def handler_snap(request):
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(paraphrased)}}], 'usage': {'prompt_tokens': 50, 'completion_tokens': 40}})
    monkeypatch.setattr(pipeline.httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handler_snap), **kw))
    res2 = await pipeline.analyze(task(), 'Agent', 'https://example.com/b', TEXT)
    assert res2.maturity is None and res2.evidence == 'An advertising agent uses MCP to support CTV performance workflows.'


async def test_daily_briefing_balances_sources_and_strips_hallucinated_links(monkeypatch):
    configure_model(monkeypatch)
    with Session.begin() as db:
        s1 = Source(name='VendorA', url='https://a.example/feed', mode='rss', status='approved', proposed_by='t', approved_by='kaz@feedmob.com')
        s2 = Source(name='VendorB', url='https://b.example/feed', mode='rss', status='approved', proposed_by='t', approved_by='kaz@feedmob.com')
        s3 = Source(name='VendorC', url='https://c.example/feed', mode='rss', status='approved', proposed_by='t', approved_by='kaz@feedmob.com')
        db.add_all([s1, s2, s3]); db.flush()
        # 5 items from VendorA (newest), 2 from VendorB, 2 from VendorC
        for idx in range(5):
            it, _ = pipeline.add_line(db, f'https://a.example/{idx}', source_id=s1.id, title=f'A {idx}', raw_text=TEXT)
            it.status, it.category, it.summary_zh, it.summary_en = 'candidate', 'platform', f'A摘要{idx}', f'A sum {idx}'
        for idx in range(2):
            it, _ = pipeline.add_line(db, f'https://b.example/{idx}', source_id=s2.id, title=f'B {idx}', raw_text=TEXT)
            it.status, it.category, it.summary_zh, it.summary_en = 'candidate', 'protocol', f'B摘要{idx}', f'B sum {idx}'
        for idx in range(2):
            it, _ = pipeline.add_line(db, f'https://c.example/{idx}', source_id=s3.id, title=f'C {idx}', raw_text=TEXT)
            it.status, it.category, it.summary_zh, it.summary_en = 'candidate', 'mcp_tools', f'C摘要{idx}', f'C sum {idx}'
        cfg = db.get(Settings, 1); cfg.data = {**cfg.data, 'budget_confirmed': True, 'budget_limit_enabled': False}

    captured_signals = []
    async def handler(request):
        body = json.loads(request.content.decode())
        sigs = json.loads(body['messages'][1]['content'])['signals']
        captured_signals.extend(sigs)
        out = {
            "title": "多厂商每日简报", "title_en": "Multi-Vendor Daily Briefing",
            "excerpt": "跨平台与协议动态汇总，覆盖多家核心厂商。", "excerpt_en": "Cross-vendor briefing covering multiple sources.",
            "content_md": f"## 核心进展\n\n参见 [真链接]({sigs[0]['url']}) 与 [编造链接](https://evil.example/fake)。\n\n" + "内容详情。" * 30,
            "content_en_md": f"## Key Shifts\n\nSee [Real]({sigs[0]['url']}) and [Fake](https://evil.example/fake).\n\n" + "Details here. " * 20,
            "players": ["VendorA", "VendorB", "VendorC"], "tags": ["CTV"], "reading_minutes": 4,
            "cited_item_ids": [s["id"] for s in sigs[:3]],
        }
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(out)}}], 'usage': {'prompt_tokens': 200, 'completion_tokens': 200}})
    original = httpx.AsyncClient
    monkeypatch.setattr(pipeline.httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handler), **kw))
    r = task('briefing')
    await pipeline.execute_run(r)
    sources_used = [s['source'] for s in captured_signals]
    assert 'VendorA' in sources_used and 'VendorB' in sources_used and 'VendorC' in sources_used
    assert sources_used.count('VendorA') <= 4
    from app.models import BlogPost
    with Session() as db:
        post = db.scalar(select(BlogPost))
        assert 'https://evil.example/fake' not in post.content_md
        assert 'https://evil.example/fake' not in post.content_en_md
        assert captured_signals[0]['url'] in post.content_md


async def test_ai_article_from_specific_items_and_concurrent_collection(human, api_headers, monkeypatch):
    configure_model(monkeypatch)
    with Session.begin() as db:
        cfg = db.get(Settings, 1); cfg.data = {**cfg.data, 'budget_confirmed': True, 'budget_limit_enabled': False}
        it1, _ = pipeline.add_line(db, 'https://example.com/deep1', title='Deep Story 1', raw_text=TEXT)
        it1.status, it1.category, it1.summary_zh, it1.summary_en = 'candidate', 'protocol', '协议摘要', 'Protocol summary'
        it2, _ = pipeline.add_line(db, 'https://example.com/q1', title='Queued 1', raw_text=TEXT)
        it3, _ = pipeline.add_line(db, 'https://example.com/q2', title='Queued 2', raw_text=TEXT)
        i1_id = it1.id

    # API client enqueueing kind='article' is forced to auto_publish=False
    r_api = human.post('/api/v1/runs', headers=api_headers, json={'kind': 'article', 'item_ids': [i1_id], 'auto_publish': True, 'idempotency_key': 'art-api-001'})
    assert r_api.status_code == 202, r_api.text
    run_id = r_api.json()['id']
    assert r_api.json()['params']['auto_publish'] is False

    async def handler_article(request):
        body = json.loads(request.content.decode())
        payload = json.loads(body['messages'][1]['content'])
        assert 'source_excerpt' in payload['articles'][0] and 'MCP' in payload['articles'][0]['source_excerpt']
        out = {
            "title": "协议深度解读", "title_en": "Deep Protocol Breakdown",
            "excerpt": "基于原文的深度技术与商业分析。", "excerpt_en": "In-depth technical and commercial analysis.",
            "content_md": "## 深度剖析\n\n参见 [Deep Story 1](https://example.com/deep1)。" + "分析内容。" * 30,
            "content_en_md": "## Deep Dive\n\nSee [Deep Story 1](https://example.com/deep1). " + "Analysis details. " * 20,
            "players": ["Example"], "tags": ["MCP"], "reading_minutes": 5, "cited_item_ids": [i1_id],
        }
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(out)}}], 'usage': {'prompt_tokens': 200, 'completion_tokens': 250}})
    original = httpx.AsyncClient
    monkeypatch.setattr(pipeline.httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handler_article), **kw))
    await pipeline.execute_run(run_id)
    from app.models import BlogPost
    with Session() as db:
        post = db.scalar(select(BlogPost).where(BlogPost.slug.like('ai-article-%')))
        assert post is not None and post.status == 'draft' and post.category == 'protocol' and post.source_item_ids == [i1_id]

    # Concurrent collection processes multiple queued items cleanly
    async def mock_analyze(*a):
        return analysis()
    monkeypatch.setattr(pipeline, 'analyze', mock_analyze)
    c_run = task('collection')
    await pipeline.execute_run(c_run)
    with Session() as db:
        assert db.get(Run, c_run).result.get('candidate') == 2


async def test_unbounded_output_tokens_unlimited_retries_and_daily_schedule(monkeypatch):
    import app.worker as worker
    configure_model(monkeypatch)
    monkeypatch.setattr(config(), 'model_max_output_tokens', None)
    seen_bodies = []
    async def handler(request):
        seen_bodies.append(json.loads(request.content.decode()))
        return httpx.Response(200, json={'choices': [{'message': {'content': analysis().model_dump_json()}}],
            'usage': {'prompt_tokens': 50, 'completion_tokens': 40}})
    original = httpx.AsyncClient
    monkeypatch.setattr(pipeline.httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handler), **kw))

    with Session.begin() as db:
        cfg = db.get(Settings, 1)
        cfg.data = {**cfg.data, 'budget_confirmed': True, 'budget_limit_enabled': False, 'max_model_attempts': 0, 'max_items_per_run': 0, 'collection_enabled': True}
        it, _ = pipeline.add_line(db, 'https://example.com/retry-unlimited', raw_text=TEXT)
        it.processing_attempts = 5
        item_id = it.id

    # max_tokens is omitted when model_max_output_tokens is None, and processing_attempts >= 5 is NOT skipped when max_model_attempts == 0
    res = await pipeline.process_item(task(), item_id)
    assert res == 'candidate'
    assert 'max_tokens' not in seen_bodies[0]

    # Saturday (2026-11-28) runs collection when collection_weekdays includes [0..6]
    monkeypatch.setattr(worker, 'now', lambda: datetime(2026, 11, 28, 1, 0, tzinfo=timezone.utc))
    schedule()
    with Session() as db:
        runs = list(db.scalars(select(Run).where(Run.schedule_key == 'schedule:collection:2026-11-28')))
        assert len(runs) == 1
