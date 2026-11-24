const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const labels = {candidate:'候选选题',needs_verification:'待核验',dismissed:'已略过',archived:'已归档',proposed:'待批准',approved:'已批准',rejected:'已拒绝',paused:'已暂停',queued:'排队中',running:'运行中',succeeded:'已完成',partial:'部分完成',failed:'失败',waiting_budget:'等待配置或预算',collection:'信息采集',discovery:'来源发现',pilot:'成本试运行',import:'链接补录',platform:'平台动态',protocol:'协议标准',buy_sell_agent:'买卖方 Agent',mcp_tools:'MCP 工具',market_map:'市场地图',machine_source_grounded:'机器核对原文',human_edited:'人工或客户端已编辑',unverified:'未核验',research_observation:'研究记录待审',rss:'RSS / Atom',html:'网页栏目',github:'版本记录',manual:'手动补录'};
Object.assign(labels,{weekly:'每周一次',weekdays:'每个工作日',daily:'每天'});
const categories = ['platform','protocol','buy_sell_agent','mcp_tools','market_map'];
const tag = x => `<span class="tag ${esc(x)}">${esc(labels[x] || x)}</span>`;
const date = v => v ? new Date(v).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false}) : '未知';
const options = (values,current,empty='') => `${empty ? `<option value="">${empty}</option>` : ''}${values.map(v=>`<option value="${esc(v)}" ${v===current?'selected':''}>${esc(labels[v]||v)}</option>`).join('')}`;
let me, settings, rows=[], sourceRows=[], offset=0, total=0, filter={q:'',category:'',status:'',deleted:false}, sourceStatus='proposed', sourceDeleted=false;
let formHandler, loginConfig;
function notice(text,error=false){const n=$('#notice');n.textContent=text;n.classList.toggle('error',error);n.hidden=false;}
async function api(path,method='GET',body){
  const r=await fetch('/api/v1'+path,{method,headers:{'Content-Type':'application/json',...(me?{'X-CSRF-Token':me.csrf}:{})},...(body?{body:JSON.stringify(body)}:{})});
  const data=await r.json();
  if(!r.ok){if(r.status===401){$('#workspace').hidden=true;$('#login').hidden=false;}throw Error(typeof data.detail==='string'?data.detail:JSON.stringify(data.detail));}
  return data;
}
function heading(title,description,actions=''){return `<div class="page-heading"><div><h1>${title}</h1><p class="muted">${description}</p></div><div class="actions">${actions}</div></div>`;}
function button(action,text,id='',kind='quiet'){return `<button class="${kind}" data-action="${action}" data-id="${esc(id)}">${text}</button>`;}
function field(name,label,value='',type='text',help=''){return `<label class="field">${label}<input name="${name}" type="${type}" value="${esc(value)}">${help?`<small>${help}</small>`:''}</label>`;}
function area(name,label,value=''){return `<label class="field">${label}<textarea name="${name}">${esc(value)}</textarea></label>`;}
function select(name,label,values,value){return `<label class="field">${label}<select name="${name}">${options(values,value)}</select></label>`;}
function modal(title,fields,handler){$('#editor-title').textContent=title;$('#editor-fields').innerHTML=fields;formHandler=handler;$('#editor').showModal();}
$('#close-editor').onclick=()=>$('#editor').close();
$('#editor-form').onsubmit=async e=>{e.preventDefault();const b=e.target.querySelector('[type=submit]');b.disabled=true;try{const reload=await formHandler(new FormData(e.target));$('#editor').close();if(reload!==false)await load();}catch(err){notice(err.message,true);}finally{b.disabled=false;}};
function view(){return location.hash.slice(1)||'items';}
async function refreshContext(){
  const [s,c]=await Promise.all([api('/stats'),api('/settings')]);settings=c;
  $('#count-items').textContent=s.items;$('#count-pending').textContent=s.pending_sources||'';
  $('#schedule-label').textContent=c.collection_enabled?'工作日采集已启用 · 北京时间':'定时运行未启用';
  return s;
}
async function load(){
  try{
    const v=view(), names={items:'选题池',sources:'信息来源',runs:'采集记录',settings:'运行设置',access:'接入管理',audit:'修改记录'};
    $('#breadcrumb').textContent=names[v]||'选题池';document.querySelectorAll('[data-view]').forEach(a=>a.classList.toggle('active',a.dataset.view===v));
    const stats=await refreshContext();
    if(v==='sources')await sourcesView();else if(v==='runs')await runsView();else if(v==='settings')settingsView();else if(v==='access')await accessView();else if(v==='audit')await auditView();else await itemsView(stats);
  }catch(e){notice(e.message,true);}
}
async function itemsView(s){
  const query=new URLSearchParams({q:filter.q,category:filter.category,status:filter.status,deleted:filter.deleted,limit:25,offset});
  for(const [k,v] of [...query])if(v==='')query.delete(k);
  const result=await api('/items?'+query);rows=result.items;total=result.total;
  $('#content').innerHTML=heading('从变化中，找到选题','先看发生了什么，再判断为什么值得写。候选内容保留原文依据。',button('import','补录链接')+button('export','导出数据')+button('pilot',!settings.budget_confirmed&&s.trial_remaining.model===0?'试运行额度已用完':'试运行 5 条','',''))+
  `<div class="coverage-bar"><span><strong>${s.by_status.candidate||0}</strong>候选选题</span><span><strong>${s.by_status.needs_verification||0}</strong>待核验</span><span><strong>${s.approved_sources}</strong>已批准来源</span><span>累计估算 US$ ${Number(s.estimated_usd).toFixed(4)}${s.unpriced_calls?"（另有 "+s.unpriced_calls+" 次未定价调用）":""}</span></div>`+
  (!settings.budget_confirmed?'<div class="note">先完成小批量费用实测，再确认预算并开启定时采集。未配置模型时，线索会保留为待核验。</div>':'')+
  `<form id="filters" class="filters"><input aria-label="搜索选题" name="q" placeholder="搜索标题、摘要或玩家" value="${esc(filter.q)}"><select name="category" aria-label="分类">${options(categories,filter.category,'全部分类')}</select><select name="status" aria-label="状态">${options(['candidate','needs_verification','dismissed','archived'],filter.status,'全部状态')}</select><select name="deleted" aria-label="回收站"><option value="false" ${!filter.deleted?'selected':''}>正常记录</option><option value="true" ${filter.deleted?'selected':''}>回收站</option></select><button>筛选</button></form>`+
  `<div class="panel">${rows.length?rows.map(i=>`<article class="item-row"><div><div class="row-meta">${tag(i.category||'未分类')}${tag(i.status)}<span>发布 ${i.published_at?date(i.published_at):esc(i.published_date||"未知")}</span></div><h2><a href="${esc(i.url)}" target="_blank" rel="noopener noreferrer">${esc(i.title)}</a></h2><p>${esc(i.summary_zh||'尚未生成摘要。可查看采集记录或检查模型配置。')}</p>${i.angle_zh?`<p><strong>选题判断</strong> ${esc(i.angle_zh)}</p>`:''}<div class="row-meta"><span>${esc(labels[i.verification]||i.verification)}</span><span>采集 ${date(i.collected_at)}</span>${i.maturity?`<span>成熟度 ${esc(i.maturity)}</span>`:''}</div><details><summary>英文内容与证据</summary><p>${esc(i.summary_en||'尚无英文摘要')}</p><p>${esc(i.angle_en)}</p><div class="evidence">${esc(i.evidence||'尚无原文证据')}</div><p class="muted">${esc(i.processing_error||'')}</p></details></div><div class="row-actions">${i.deleted_at?button('restore-item','恢复',i.id):button('edit-item','编辑',i.id)+(i.processing_error&&!i.manually_edited?button('retry-item','重新处理',i.id):'')+button('delete-item','移入回收站',i.id,'danger')}${button('item-history','修改记录',i.id)}</div></article>`).join(''):`<div class="empty"><h2>${filter.deleted?'回收站为空':'还没有符合条件的选题'}</h2><p>批准信息来源并运行采集，或补录一条原文链接。模型处理后的候选会显示在这里。</p>${button('import','补录链接','','')}</div>`}</div>`+
  `<div class="pagination"><span class="muted">共 ${total} 条 · 当前 ${total?offset+1:0}–${Math.min(offset+25,total)}</span><div class="actions">${button('prev','上一页')}${button('next','下一页')}</div></div>`;
  const pilotButton=document.querySelector('[data-action=pilot]');if(pilotButton&&!settings.budget_confirmed&&s.trial_remaining.model===0){pilotButton.disabled=true;pilotButton.title='需要先确认模型计价与预算';}
  $('#filters').onsubmit=e=>{e.preventDefault();const f=new FormData(e.target);filter={q:f.get('q'),category:f.get('category'),status:f.get('status'),deleted:f.get('deleted')==='true'};offset=0;load();};
}
async function sourcesView(){
  sourceRows=await api('/sources?deleted='+sourceDeleted+(sourceStatus?'&status='+sourceStatus:''));
  $('#content').innerHTML=heading('持续关注哪些声音','新来源由 Agent 发现，由你决定是否开始持续采集。',button('add-source','提议信息源','','')+button('discover','发现新来源'))+
  `<div class="note">批准人：${esc(settings.capabilities.approver_email)}。社媒来源先按手动补录管理。更换地址或采集方式会重新进入待批准。</div>`+
  `<div class="filters"><select id="source-status" aria-label="来源状态">${options(['proposed','approved','rejected','paused'],sourceStatus,'全部来源')}</select>${button('toggle-source-trash',sourceDeleted?'查看正常来源':'查看回收站')}</div><div class="panel">${sourceRows.length?sourceRows.map(s=>`<article class="item-row"><div><div class="row-meta">${tag(s.status)}${tag(s.mode)}<span>${esc(s.channel)}</span></div><h2>${esc(s.name)}</h2><a href="${esc(s.url)}" target="_blank" rel="noopener noreferrer">${esc(s.url)}</a><p>${esc(s.reason)}</p><div class="row-meta"><span>最近成功 ${date(s.last_success_at)}</span>${s.last_error?`<span>${esc(s.last_error)}</span>`:''}</div></div><div class="row-actions">${s.deleted_at?button('restore-source','恢复',s.id):button('edit-source','编辑',s.id)+(me.can_approve?(s.status==='proposed'?button('approve-source','批准启用',s.id,'')+button('reject-source','拒绝',s.id):button('resubmit-source','重新提审',s.id)+(s.status==='approved'?button('pause-source','暂停',s.id):'')):'')+button('delete-source','移入回收站',s.id,'danger')}</div></article>`).join(''):'<div class="empty"><h2>当前筛选下没有来源</h2><p>可切换来源状态查看其他记录，或提议新的官方来源。</p></div>'}</div>`;
  $('#source-status').onchange=e=>{sourceStatus=e.target.value;load();};
}
async function runsView(){
  const [runs,usage]=await Promise.all([api('/runs'),api('/usage')]);
  $('#content').innerHTML=heading('每一次采集，都有记录','区分没有新内容、来源访问失败，以及等待模型配置或预算。',button('collect','运行采集','','')+button('discover','发现新来源'))+
  `<div class="panel table-wrap"><table><thead><tr><th>任务</th><th>状态</th><th>时间（北京）</th><th>结果或异常</th></tr></thead><tbody>${runs.map(r=>`<tr><td>${esc(labels[r.kind]||r.kind)}<br><small>${esc(r.id)}</small></td><td>${tag(r.state)}</td><td>${date(r.created_at)}</td><td>${esc(r.error||JSON.stringify(r.result))}</td></tr>`).join('')||'<tr><td colspan="4">还没有运行记录。可先从5条内容的成本试运行开始。</td></tr>'}</tbody></table></div><h2 style="margin-top:30px">调用用量</h2><p class="muted">估算基于配置的供应商单价。失败或无法确定用量的调用保留费用预留，最终账单以供应商记录为准。</p><div class="panel table-wrap"><table><thead><tr><th>服务 / 模型</th><th>调用状态</th><th>输入 / 输出 tokens</th><th>估算 US$</th><th>时间</th></tr></thead><tbody>${usage.map(u=>`<tr><td>${esc(u.kind)} ${esc(u.model)}</td><td>${esc(u.state)}</td><td>${u.input_tokens??'未知'} / ${u.output_tokens??'未知'}</td><td>${u.estimated_usd===null?"未定价":Number(u.estimated_usd).toFixed(6)}</td><td>${date(u.created_at)}</td></tr>`).join('')||'<tr><td colspan="5">尚未调用模型或搜索服务。</td></tr>'}</tbody></table></div>`;
}
function numberField(name,label,min,max){return `<label class="field">${label}<input name="${name}" type="number" min="${min}" max="${max}" step="${name==='daily_budget_usd'?'0.01':'1'}" value="${esc(settings[name]??'')}"></label>`;}
function check(name,label){return `<label class="field check"><input type="checkbox" name="${name}" ${settings[name]?'checked':''}>${label}</label>`;}
function settingsView(){
  $('#content').innerHTML=heading('运行设置','采集与来源发现分别排程，统一按北京时间执行。')+
  `<form id="settings-form"><section class="form-section"><h2>信息采集</h2>${check('collection_enabled','开启定时采集')}<div class="form-grid">${numberField('collection_hour','采集小时',0,23)}${numberField('collection_minute','采集分钟',0,59)}${field('collection_weekdays','采集工作日',settings.collection_weekdays.join(','),'text','0为周一，6为周日；用英文逗号分隔。')}${numberField('max_items_per_run','每轮最多处理条目',1,500)}</div></section>
  <section class="form-section"><h2>主动发现来源</h2>${check('discovery_enabled','开启定时来源发现')}${select('discovery_frequency','来源发现频率',['weekly','weekdays','daily'],settings.discovery_frequency||'weekly')}<div class="form-grid">${numberField('discovery_weekday','星期（0周一–6周日）',0,6)}${numberField('discovery_hour','运行小时',0,23)}${numberField('discovery_max_searches','每轮最多搜索次数',1,100)}${numberField('discovery_max_proposals','每轮最多新来源建议',1,100)}</div>${area('discovery_queries','搜索方向：每行一条',settings.discovery_queries.join('\n'))}<p class="muted">最多执行所配置次数与搜索方向数量中较小的一项；新来源在你批准前不会采集。</p></section>
  <section class="form-section"><h2>费用与重试</h2>${check('budget_confirmed','已完成费用实测，确认日预算')}<div class="form-grid">${numberField('daily_budget_usd','每日预算（US$）',0.01,1000)}${numberField('max_model_attempts','每条最多模型尝试次数',1,3)}</div><p class="muted">确认预算前，模型与搜索各最多5次试运行调用。模型、搜索计价及服务凭据由服务器配置提供。</p></section><button>保存运行设置</button></form>`;
  $('#settings-form').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target),data={};
    for(const k of ['collection_enabled','discovery_enabled','budget_confirmed'])data[k]=f.get(k)==='on';
    for(const k of ['collection_hour','collection_minute','max_items_per_run','discovery_weekday','discovery_hour','discovery_max_searches','discovery_max_proposals','max_model_attempts'])data[k]=Number(f.get(k));
    data.discovery_frequency=f.get('discovery_frequency');
    data.daily_budget_usd=f.get('daily_budget_usd')?Number(f.get('daily_budget_usd')):null;
    data.collection_weekdays=f.get('collection_weekdays').split(',').map(x=>Number(x.trim()));data.discovery_queries=f.get('discovery_queries').split('\n').map(x=>x.trim()).filter(Boolean);data.version=settings.version;
    try{await api('/settings','PUT',data);notice('运行设置已保存');await load();}catch(err){notice(err.message,true);}};
}
async function accessView(){
  const keys=await api('/keys');
  $('#content').innerHTML=heading('把 Agent 接进来','每个客户端使用独立凭证，方便识别调用来源与单独撤销。',button('create-key','创建客户端凭证','',''))+
  `<div class="note">所有 FeedMob Workspace 登录成员均为管理员。来源批准与预算确认只允许指定审批人本人操作。</div><div id="key-result"></div><div class="panel table-wrap"><table><thead><tr><th>客户端</th><th>创建者</th><th>权限</th><th>状态</th><th>操作</th></tr></thead><tbody>${keys.map(k=>`<tr><td>${esc(k.name)}</td><td>${esc(k.owner)}</td><td>${k.scope==='write'?'读取与编辑':'只读'}</td><td>${k.revoked?'已撤销':'有效'}</td><td>${!k.revoked?button('revoke-key','撤销',k.id,'danger'):''}</td></tr>`).join('')||'<tr><td colspan="5">创建 Codex 或 Claude Code 的独立凭证。</td></tr>'}</tbody></table></div><section class="form-section" style="margin-top:24px"><h2>客户端连接</h2><p>远程 MCP 地址：<code>${esc(location.origin)}/mcp</code></p><p class="muted">凭证只显示一次。将它保存为客户端环境变量，不要贴进聊天或提交到代码仓库。</p><h3>Codex</h3><pre>codex mcp add feedmob-intake --url ${esc(location.origin)}/mcp --bearer-token-env-var FEEDMOB_INTAKE_TOKEN</pre><h3>Claude Code 项目配置</h3><pre>${esc(JSON.stringify({mcpServers:{'feedmob-intake':{type:'http',url:location.origin+'/mcp',headers:{Authorization:'Bearer ${FEEDMOB_INTAKE_TOKEN}'}}}},null,2))}</pre></section>`;
}
async function auditView(id=''){
  const logs=await api('/audit'+(id?'?entity_id='+encodeURIComponent(id):''));
  $('#content').innerHTML=heading('修改记录','保留每次内容、来源及配置变更的操作人和数据版本。')+`<div class="panel table-wrap"><table><thead><tr><th>时间</th><th>操作人</th><th>动作</th><th>版本快照</th></tr></thead><tbody>${logs.map(l=>`<tr><td>${date(l.created_at)}</td><td>${esc(l.actor)}</td><td>${esc(l.action)}</td><td><details><summary>查看快照</summary><pre>${esc(JSON.stringify(l.snapshot,null,2))}</pre></details></td></tr>`).join('')||'<tr><td colspan="4">暂无修改记录。</td></tr>'}</tbody></table></div>`;
}
async function run(kind,url=null){const r=await api('/runs','POST',{kind,url,idempotency_key:crypto.randomUUID()});notice('任务已排队，可在采集记录查看结果。任务编号：'+r.id);await load();}
async function action(name,id){
  if(name==='prev'){offset=Math.max(0,offset-25);return load();}if(name==='next'){if(offset+25<total)offset+=25;return load();}
  if(name==='pilot'||name==='collect'||name==='discover')return run({pilot:'pilot',collect:'collection',discover:'discovery'}[name]);
  if(name==='toggle-source-trash'){sourceDeleted=!sourceDeleted;sourceStatus=sourceDeleted?'':'proposed';return load();}
  if(name==='import')return modal('补录原文链接',field('url','公开原文链接','','url'),f=>run('import',f.get('url')));
  if(name==='add-source'||name==='edit-source'){
    const s=sourceRows.find(x=>x.id===id)||{};
    return modal(id?'编辑信息来源':'提议信息来源',field('name','来源名称',s.name)+field('url','RSS、栏目或版本记录地址',s.url,'url')+select('mode','采集方式',['rss','html','github','manual'],s.mode||'rss')+area('reason','推荐理由与覆盖范围',s.reason),async f=>{
      const data=Object.fromEntries(f);if(id)data.version=s.version;
      await api('/sources'+(id?'/'+id:''),id?'PATCH':'POST',data);notice('来源已保存；新增或改变地址的来源需要批准后启用。');});
  }
  if(name==='edit-item'){
    const i=rows.find(x=>x.id===id);return modal('编辑选题',field('title','原文标题',i.title)+area('summary_zh','中文摘要',i.summary_zh)+area('summary_en','English summary',i.summary_en)+area('angle_zh','中文选题理由',i.angle_zh)+area('angle_en','Editorial angle',i.angle_en)+select('category','分类',categories,i.category)+select('status','状态',['candidate','needs_verification','dismissed','archived'],i.status),async f=>{await api('/items/'+id,'PATCH',{...Object.fromEntries(f),version:i.version});notice('选题已保存，后续自动采集不会覆盖本次编辑。');});
  }
  if(name==='retry-item'){const i=rows.find(x=>x.id===id);await api('/items/'+id+'/retry','POST',{version:i.version});notice('条目已排队重新处理，调用仍受预算限制。');return load();}
  const match=name.match(/^(approve|reject|pause|resubmit|delete|restore)-(source|item)$/);
  if(match){const [,op,entity]=match;const row=(entity==='item'?rows:sourceRows).find(x=>x.id===id);await api('/'+(entity==='item'?'items':'sources')+'/'+id+'/'+op,'POST',{version:row.version});notice('操作已保存');return load();}
  if(name==='item-history')return auditView(id);
  if(name==='create-key')return modal('创建客户端凭证',field('name','客户端名称，例如 Codex')+select('scope','权限',['write','read'],'write'),async f=>{
    const k=await api('/keys','POST',Object.fromEntries(f));$('#editor').close();await load();$('#key-result').innerHTML=`<div class="key-result"><strong>请现在保存凭证，仅显示这一次</strong><pre>${esc(k.token)}</pre><button class="quiet" id="hide-key">已保存，隐藏凭证</button></div>`;$('#hide-key').onclick=()=>$('#key-result').replaceChildren();return false;
  });
  if(name==='revoke-key'){await api('/keys/'+id,'DELETE');notice('凭证已撤销');return load();}
  if(name==='export'){
    let next=0,data={schema_version:1,sources:[],items:[]};do{const page=await api('/export?offset='+next);data.sources=page.sources;data.items.push(...page.items);next=page.next_offset;}while(next!==null);
    const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download='advertising-intake.json';a.click();URL.revokeObjectURL(url);notice('数据已导出');
  }
}
document.addEventListener('click',async e=>{const b=e.target.closest('[data-action]');if(!b)return;b.disabled=true;try{await action(b.dataset.action,b.dataset.id);}catch(err){notice(err.message,true);}finally{b.disabled=false;}});
window.addEventListener('hashchange',()=>{offset=0;$('#notice').hidden=true;window.scrollTo(0,0);load();});
$('#refresh').onclick=load;
$('#logout').onclick=async()=>{try{await api('/logout','POST',{});location.reload();}catch(e){notice(e.message,true);}};
async function login(path,body={}){
  const r=await fetch('/auth/'+path,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':loginConfig.csrf},body:JSON.stringify(body)});
  const data=await r.json();if(!r.ok)throw Error(data.detail);await bootstrap();
}
async function bootstrap(){
  try{me=await api('/me');$('#identity').textContent=me.email;$('#login').hidden=true;$('#workspace').hidden=false;await load();}
  catch{
    $('#notice').hidden=true;$('#workspace').hidden=true;$('#login').hidden=false;loginConfig=await(await fetch('/auth/config')).json();
    $('#dev-login').hidden=!loginConfig.dev_login;$('#dev-login').onclick=()=>login('dev').catch(e=>$('#login-note').textContent=e.message);
    if(loginConfig.google_client_id){
      const init=()=>{google.accounts.id.initialize({client_id:loginConfig.google_client_id,hd:loginConfig.domain,callback:r=>login('google',{credential:r.credential}).catch(e=>$('#login-note').textContent=e.message)});google.accounts.id.renderButton($('#google-signin'),{theme:'outline',size:'large',text:'signin_with',locale:'zh_CN'});};
      if(window.google)init();else{const script=document.createElement('script');script.src='https://accounts.google.com/gsi/client';script.onload=init;script.onerror=()=>$('#login-note').textContent='Google 登录组件未加载，请检查网络后刷新。';document.head.append(script);}
    }else $('#login-note').textContent=loginConfig.dev_login?'开发环境：仅本机可使用开发登录。':'Google 登录尚未配置，请联系管理员。';
  }
}
bootstrap();
