import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from sqlalchemy import select, func
from app.models import Session, Source, Item, Run, Settings, Usage, Credential, Audit, DEFAULTS
from app.auth import issue
from app.pipeline import add_line, reserve, BudgetWait
from app import service
from app.schemas import ItemPatch
import pytest


def proposed(human):
    r = human.post('/api/v1/sources', json={"name":"IAB", "url":"https://example.com/feed", "mode":"rss"})
    assert r.status_code == 201, r.text
    return r.json()


def test_anonymous_and_revocation(client, api_headers):
    assert client.get('/api/v1/items').status_code == 401
    assert client.get('/api/v1/items', headers=api_headers).status_code == 200
    with Session.begin() as db:
        db.scalar(select(Credential).where(Credential.kind=='api')).revoked=True
    assert client.get('/api/v1/items', headers=api_headers).status_code == 401
    assert client.post('/mcp', headers=api_headers, json={}).status_code == 401


def test_only_human_approver_can_enable_source(human, api_headers, public_dns):
    s=proposed(human)
    r=human.post(f'/api/v1/sources/{s["id"]}/approve', json={"version":s['version']}, headers=api_headers)
    assert r.status_code == 403
    with Session.begin() as db:
        row, token=issue(db,"other@feedmob.com","other","session",hours=1)
        csrf=row.id
    human.cookies.set('intake_session',token)
    r=human.post(f'/api/v1/sources/{s["id"]}/approve',json={"version":s['version']},headers={"X-CSRF-Token":csrf})
    assert r.status_code == 403
    assert human.get('/api/v1/sources').status_code == 200


def test_approval_address_change_and_restore_require_reapproval(human, public_dns):
    s=proposed(human)
    s=human.post(f'/api/v1/sources/{s["id"]}/approve',json={"version":s['version']}).json()
    assert s['status']=='approved'
    s=human.patch(f'/api/v1/sources/{s["id"]}',json={"version":s['version'],"url":"https://example.org/rss"}).json()
    assert s['status']=='proposed' and s['approved_by'] is None
    s=human.post(f'/api/v1/sources/{s["id"]}/delete',json={"version":s['version']}).json()
    assert len(human.get('/api/v1/sources').json())==0
    s=human.post(f'/api/v1/sources/{s["id"]}/restore',json={"version":s['version']}).json()
    assert s['status']=='proposed' and s['deleted_at'] is None


def test_csrf_required_for_human_writes(human):
    assert human.post('/api/v1/keys',json={"name":"Codex"},headers={"Origin":"https://evil.example"}).status_code==403
    assert human.post('/api/v1/keys',json={"name":"Codex"},headers={"X-CSRF-Token":"bad"}).status_code==403


def test_readonly_token_cannot_write(client, public_dns):
    with Session.begin() as db:
        _,token=issue(db,"kaz@feedmob.com","reader",scope="read")
    h={"Authorization":"Bearer "+token}
    assert client.get('/api/v1/items',headers=h).status_code==200
    assert client.post('/api/v1/sources',headers=h,json={"name":"x","url":"https://example.com"}).status_code==403


def test_versions_edits_soft_delete_and_dedupe(human):
    with Session.begin() as db:
        row,_=add_line(db,'https://example.com/article?utm_source=tracker')
        id,version=row.id,row.version
    r=human.patch('/api/v1/items/'+id,json={"version":version,"summary_zh":"我编辑的摘要"})
    assert r.status_code==200
    row=r.json(); assert row['version']==version+1 and row['manually_edited']
    assert human.patch('/api/v1/items/'+id,json={"version":version,"title":"覆盖"}).status_code==409
    row=human.post(f'/api/v1/items/{id}/delete',json={"version":row['version']}).json()
    with Session.begin() as db:
        duplicate,fresh=add_line(db,'https://example.com/article')
        assert not fresh and duplicate.deleted_at
    assert human.get('/api/v1/items').json()['total']==0
    assert human.post(f'/api/v1/items/{id}/restore',json={"version":row['version']}).status_code==200
    assert human.get('/api/v1/items').json()['total']==1


def test_candidate_requires_bilingual_content(human):
    with Session.begin() as db:
        row,_=add_line(db,'https://example.com/article'); id=row.id
    assert human.patch('/api/v1/items/'+id,json={"version":1,"status":"candidate"}).status_code==422


def test_stats_export_and_audit(human):
    with Session.begin() as db:
        for i in range(105):
            row,_=add_line(db,f'https://example.com/article/{i}')
            row.category='protocol'
    page=human.get('/api/v1/export').json()
    assert page['schema_version']==1 and len(page['items'])==100 and page['next_offset']==100
    page2=human.get('/api/v1/export?offset=100').json()
    assert len(page2['items'])==5 and page2['next_offset'] is None
    assert human.get('/api/v1/stats').json()['by_category']=={'protocol':105}
    id=page['items'][0]['id']
    human.patch('/api/v1/items/'+id,json={"version":page['items'][0]['version'],"title":"修正标题"})
    audit=human.get('/api/v1/audit?entity_id='+id).json()
    assert audit[0]['snapshot']['title']=='修正标题'


def test_schedules_cannot_enable_before_budget(human):
    data=copy.deepcopy(DEFAULTS);data.update(version=1,collection_enabled=True)
    assert human.put('/api/v1/settings',json=data).status_code==409
    data.update(budget_confirmed=True,daily_budget_usd=1)
    assert human.put('/api/v1/settings',json=data).status_code==409


def test_trial_cap_survives_new_runs_and_failure():
    for n in range(5):
        reserve(str(n),'model',.01)
    with pytest.raises(BudgetWait): reserve('new-run','model',.01)


def test_daily_budget_reservation_is_atomic():
    with Session.begin() as db:
        cfg=db.get(Settings,1); cfg.data={**cfg.data,'budget_confirmed':True,'daily_budget_usd':.03}
    def call(i):
        try: reserve(str(i),'model',.01);return True
        except BudgetWait:return False
    with ThreadPoolExecutor(max_workers=8) as pool:
        results=list(pool.map(call,range(8)))
    assert sum(results)==3


def test_manual_task_idempotency_and_budget(human, public_dns):
    body={"kind":"pilot","idempotency_key":"same-event-key"}
    first=human.post('/api/v1/runs',json=body)
    second=human.post('/api/v1/runs',json=body)
    assert first.status_code==202 and second.json()['id']==first.json()['id']
    assert human.post('/api/v1/runs',json={"kind":"collection","idempotency_key":"different-event"}).status_code==409


def test_google_rejects_wrong_domain(client,monkeypatch):
    from app.config import config
    monkeypatch.setattr(config(),'google_client_id','test-client')
    monkeypatch.setattr('app.main.id_token.verify_oauth2_token',lambda *a:{'email':'x@elsewhere.com','email_verified':True,'hd':'elsewhere.com'})
    cfg=client.get('/auth/config').json()
    r=client.post('/auth/google',json={'credential':'test'},headers={'Origin':'http://localhost:8001','X-CSRF-Token':cfg['csrf']})
    assert r.status_code==403


def test_google_requires_workspace_claim(client,monkeypatch):
    from app.config import config
    monkeypatch.setattr(config(),'google_client_id','test-client')
    monkeypatch.setattr('app.main.id_token.verify_oauth2_token',lambda *a:{'email':'x@feedmob.com','email_verified':True})
    cfg=client.get('/auth/config').json()
    assert client.post('/auth/google',json={'credential':'test'},headers={'Origin':'http://localhost:8001','X-CSRF-Token':cfg['csrf']}).status_code==403


def test_keys_are_shown_once_and_hash_never_exported(human):
    key=human.post('/api/v1/keys',json={'name':'Claude Code'}).json()
    assert key['token'] and 'token_hash' not in key
    assert key['token'] not in human.get('/api/v1/keys').text
    assert 'token_hash' not in human.get('/api/v1/audit').text


def test_collection_budget_is_independent_of_unconfigured_discovery(human,monkeypatch):
    from app.config import config
    for k,v in {'model_api_key':'test','model_name':'test-model','model_input_usd_per_million':1.,'model_output_usd_per_million':2.}.items():monkeypatch.setattr(config(),k,v)
    with Session.begin() as db:
        db.add(Usage(run_id='pilot',kind='model',state='succeeded',model='test-model',input_tokens=100,output_tokens=80,reserved_usd=.01,estimated_usd=.00026))
    data=copy.deepcopy(DEFAULTS);data.update(version=1,budget_confirmed=True,daily_budget_usd=1,collection_enabled=True)
    result=human.put('/api/v1/settings',json=data)
    assert result.status_code==200,result.text
    data.update(version=result.json()['version'],discovery_enabled=True)
    assert human.put('/api/v1/settings',json=data).status_code==409


def test_unpriced_pilot_reconciled_with_explicit_rates(human,monkeypatch):
    from app.config import config
    for k,v in {'model_name':'test-model','model_input_usd_per_million':1.,'model_output_usd_per_million':2.}.items():monkeypatch.setattr(config(),k,v)
    with Session.begin() as db:
        db.add(Usage(run_id='pilot',kind='model',state='succeeded_unpriced',model='test-model',input_tokens=100,output_tokens=80,reserved_usd=None,estimated_usd=None))
    data=copy.deepcopy(DEFAULTS);data.update(version=1,budget_confirmed=True,daily_budget_usd=1)
    result=human.put('/api/v1/settings',json=data)
    assert result.status_code==200,result.text
    with Session() as db:
        row=db.scalar(select(Usage));assert row.state=='succeeded' and row.estimated_usd==pytest.approx(.00026)
        assert row.pricing_basis['priced_after_pilot'] is True


def test_budget_limit_can_be_toggled_by_approver_only(human):
    with Session.begin() as db:
        db.add(Usage(run_id='pilot',kind='model',state='succeeded',model='test-model',input_tokens=10,output_tokens=10,reserved_usd=.01,estimated_usd=.01))
        row, token = issue(db, "other@feedmob.com", "other", "session", hours=1)
        other_csrf = row.id

    data = copy.deepcopy(DEFAULTS)
    data.update(version=1, budget_confirmed=True, budget_limit_enabled=False, daily_budget_usd=0.01)

    # Non-approver cannot disable daily budget cap
    orig_session = human.cookies.get("intake_session")
    human.cookies.set("intake_session", token)
    r403 = human.put('/api/v1/settings', json=data, headers={"Origin": "http://localhost:8001", "X-CSRF-Token": other_csrf})
    assert r403.status_code == 403
    human.cookies.set("intake_session", orig_session)

    # Approver disables daily budget cap -> reserve succeeds past daily_budget_usd
    r200 = human.put('/api/v1/settings', json=data)
    assert r200.status_code == 200, r200.text
    assert r200.json()["budget_limit_enabled"] is False
    reserve("r-unlimited-1", "model", 0.5)
    reserve("r-unlimited-2", "model", 0.5)

    # Re-enabling budget cap enforces daily_budget_usd again
    data2 = copy.deepcopy(DEFAULTS)
    data2.update(version=r200.json()["version"], budget_confirmed=True, budget_limit_enabled=True, daily_budget_usd=0.01)
    assert human.put('/api/v1/settings', json=data2).status_code == 200
    with pytest.raises(BudgetWait):
        reserve("r-capped", "model", 0.5)
