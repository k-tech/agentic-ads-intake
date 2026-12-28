import { competitorsTitle, performanceTitle, performanceView } from './performance.js?v=agentic-insights-3';

const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

const LABELS = {
  zh: {
    candidate:'候选选题', needs_verification:'待 AI 核验', dismissed:'已略过', archived:'已归档',
    draft:'草稿', published:'已发布', proposed:'待批准', approved:'已批准', rejected:'已拒绝', paused:'已暂停',
    queued:'排队中', running:'运行中', succeeded:'已完成', partial:'部分完成', failed:'失败', waiting_budget:'等待配置或预算',
    collection:'信息采集', discovery:'来源发现', pilot:'成本试运行', import:'链接补录', article:'AI 深度成文',
    briefing:'深度综述', platform:'平台动态', protocol:'协议标准', buy_sell_agent:'买卖方 Agent', mcp_tools:'MCP 工具', market_map:'市场地图',
    machine_source_grounded:'机器核对原文', human_edited:'人工或客户端已编辑', unverified:'待 AI 自动处理', research_observation:'研究记录待审',
    rss:'RSS / Atom', html:'网页栏目', github:'版本记录', manual:'手动补录', reddit:'Reddit（TikHub）',
    weekly:'每周一次', weekdays:'每个工作日', daily:'每天',
    available:'已上线', release_candidate:'候选发布', beta:'测试中', announced:'已公布',
    uncertain:'用量未确认', reserved:'已预留',
  },
  en: {
    candidate:'Candidate', needs_verification:'Pending AI Check', dismissed:'Dismissed', archived:'Archived',
    draft:'Draft', published:'Published', proposed:'Pending Approval', approved:'Approved', rejected:'Rejected', paused:'Paused',
    queued:'Queued', running:'Running', succeeded:'Succeeded', partial:'Partial', failed:'Failed', waiting_budget:'Waiting Budget',
    collection:'Collection', discovery:'Discovery', pilot:'Pilot Run', import:'URL Import', article:'AI Deep Article',
    briefing:'Briefing', platform:'Platforms', protocol:'Protocols', buy_sell_agent:'Buy/Sell Agents', mcp_tools:'MCP Tools', market_map:'Market Map',
    machine_source_grounded:'Source-Grounded', human_edited:'Human / Client Edited', unverified:'Queued for AI', research_observation:'Research Note',
    rss:'RSS / Atom', html:'Official Web', github:'GitHub Releases', manual:'Manual / Social', reddit:'Reddit (TikHub)',
    weekly:'Weekly', weekdays:'Weekdays', daily:'Daily',
    available:'Available', release_candidate:'Release Candidate', beta:'Beta', announced:'Announced',
    uncertain:'Usage Unconfirmed', reserved:'Reserved',
  },
};

const UI = {
  zh: {
    pageTitle: '控制面板 · 智能体广告洞察 · FeedMob',
    loginTitle: '智能体广告洞察 · 控制面板',
    loginDesc: '把行业变化整理成有依据的选题，并审阅发布至前台博客。',
    devLogin: '本地开发登录',
    backBlog: '← 返回前台博客',
    siteName: '智能体广告洞察',
    sidebarSub: '控制面板 · Admin',
    navItems: '选题池', navPosts: '博客成稿', navSources: '信息来源', navRuns: '采集记录',
    navSettings: '运行设置', navAccess: '接入管理', navAudit: '修改记录',
    viewBlog: '查看前台博客 ↗', topBlog: '前台博客 ↗', logout: '退出登录', refresh: '刷新',
    close: '关闭', save: '保存', unknown: '未知',
    schedOn: '定时采集已启用 · 北京时间', schedOff: '定时运行未启用',
    itemsHead: '从变化中，找到选题',
    itemsSub: '由 AI 自动完成原文核验、分类打标与双语摘要，无需人工逐条确认；你可随时编辑微调。',
    importBtn: '补录链接', exportBtn: '导出数据', pilotBtn: '试运行 5 条', pilotExhausted: '试运行额度已用完', verifyNowBtn: 'AI 立即分类核验',
    pilotTitle: '需要先确认模型计价与预算',
    statCand: '候选选题', statNeedVer: '待 AI 核验', statAppSrc: '已批准来源', statCost: '累计估算 US$',
    unpricedSuffix: n => `（另有 ${n} 次未定价调用）`,
    budgetNote: '模型启用后会自动处理未分类和待核验线索（无需人工审批）；首次使用确认预算前每类最多试运行 5 次。',
    searchPlaceholder: '搜索标题、摘要或玩家', allCats: '全部分类', allStatuses: '全部状态',
    normalRecords: '正常记录', trash: '回收站', filterBtn: '筛选', uncategorized: '未分类',
    publishedLbl: '发布', collectedLbl: '采集', maturityLbl: '成熟度',
    noSummary: '尚未生成摘要。可查看采集记录或检查模型配置。',
    angleLbl: '选题判断', otherDetails: '英文内容与证据', noAltSummary: '尚无英文摘要', noEvidence: '尚无原文证据',
    restore: '恢复', edit: '编辑', aiArticleBtn: 'AI 深度成文', aiArticleSelected: n => `AI 深度成文（已选 ${n} 条）`, draftPost: '模板起草', retry: '重新处理', toTrash: '移入回收站', history: '修改记录',
    aiArticleModalTitle: n => `AI 深度成文（基于 ${n} 条已有选题）`, aiArticleTitleHint: '自定义文章标题（可选，留空由大模型自动拟题）', aiArticleAutoPub: '生成完成后直接发布至前台博客（关闭则保存为草稿）', aiArticleQueued: id => `AI 深度成文任务已排队（编号：${id}），约 30–60 秒后可在“博客成稿”查看。`,
    pickForArticle: '勾选参与合并成文',
    emptyTrash: '回收站为空', emptyItems: '还没有符合条件的选题',
    emptyItemsDesc: '批准信息来源并运行采集，或补录一条原文链接。模型处理后的候选会显示在这里。',
    pageInfo: (total, start, end) => `共 ${total} 条 · 当前 ${start}–${end}`,
    prev: '上一页', next: '下一页',
    postsHead: '编辑并发布前台博客',
    postsSub: 'AI 或编辑先整理成草稿并关联核验信源，再由团队成员审阅发布到前台站点。',
    newPost: '新建文章', draftRecent: '模板拼接起草', generateBriefing: 'AI 立即总结成稿',
    postsNote: '内置大模型每天按排程汇总新核验的信号生成博客成稿；已发布文章会实时展示在 <a href="/" target="_blank" rel="noopener noreferrer">前台博客首页</a>。',
    viewNormalPosts: '查看正常文章', viewTrash: '查看回收站',
    featuredTag: '首页主推', citedCount: n => `引用 ${n} 条信源`, noExcerpt: '尚无中文摘要',
    authorLbl: '作者', unpublished: '未发布', updatedLbl: '更新',
    publishBtn: '发布上线', unpublishBtn: '撤回草稿', archiveBtn: '归档',
    emptyPosts: '当前筛选下没有博客文章', emptyPostsDesc: '可点击“新建文章”或从候选选题一键起草，再发布到前台博客。',
    sourcesHead: '持续关注哪些声音',
    sourcesSub: '新来源由 Agent 发现，由你决定是否开始持续采集。',
    addSource: '提议信息源', discoverBtn: '发现新来源',
    approverNote: e => `批准人：${e}。更换地址或采集方式会重新进入待批准。`,
    allSources: '全部来源', viewNormalSources: '查看正常来源',
    lastSuccess: '最近采集',
    lastItemAt: '最近更新',
    noItemsYet: '暂无入库',
    itemsCountSuffix: n => `（已入库 ${n} 条）`,
    approve: '批准启用', reject: '拒绝', resubmit: '重新提审', pause: '暂停',
    emptySources: '当前筛选下没有来源', emptySourcesDesc: '可切换来源状态查看其他记录，或提议新的官方来源。',
    runsHead: '每一次采集，都有记录', runsSub: '区分没有新内容、来源访问失败，以及等待模型配置或预算。',
    runCollect: '运行采集', thTask: '任务', thStatus: '状态', thTime: '时间（北京）', thResult: '结果或异常',
    emptyRuns: '还没有运行记录。可先从5条内容的成本试运行开始。',
    usageTitle: '调用用量', usageSub: '估算基于配置的供应商单价。失败或无法确定用量的调用保留费用预留，最终账单以供应商记录为准。',
    thService: '服务 / 模型', thCallState: '调用状态', thTokens: '输入 / 输出 tokens', thEstUsd: '估算 US$', thWhen: '时间',
    unpriced: '未定价', emptyUsage: '尚未调用模型或搜索服务。',
    thCalls: '调用次数', usageDetails: n => `查看最近 ${n} 次调用明细`, runsLimitNote: '显示最近 50 次运行。',
    revokeConfirm: '撤销后该客户端立即失去访问权限，且无法恢复。确定撤销？',
    weekdayNone: '请至少选择一天采集。',
    settingsHead: '运行设置', settingsSub: '采集、来源发现与每日总结均按北京时间定时触发（不是间隔小时数）。',
    secCollection: '信息采集', chkCollection: '开启定时采集', colTime: '每日采集时间（北京时间）', colTimeHelp: '到达该时刻后，在指定星期每天自动采集一次。',
    colWeekdays: '采集日', colWeekdaysHelp: '勾选需要自动采集的日子。', maxItems: '每轮最多处理条目（0 为不限制）',
    secDiscovery: '主动发现来源', chkDiscovery: '开启定时来源发现', discFreq: '来源发现频率',
    discWeekday: '每周执行日（频率为每周时生效）', discTime: '每日发现时间（北京时间）', discTimeHelp: '到达该时刻后，按所选频率自动执行一次。', discMaxSearch: '每轮最多搜索次数', discMaxProp: '每轮最多新来源建议',
    discQueries: '搜索方向：每行一条', discNote: '最多执行所配置次数与搜索方向数量中较小的一项；新来源在你批准前不会采集。',
    secBriefing: '每日 AI 总结成稿', chkBriefing: '开启每日大模型自动总结成稿', chkBriefingAutoPub: '生成后直接发布至前台博客（关闭则保存为草稿）',
    briefTime: '每日总结时间（北京时间）', briefNote: '每天到达设定时间（北京时间）自动运行一次，汇总近期新增已核验信号生成中英双语成稿；若当日无新增候选则会跳过。',
    secBudget: '费用与重试', chkBudget: '已完成试运行确认，允许正式运行', chkBudgetLimit: '启用每日额度限制（关闭后不限每日额度，仅记录调用用量）', dailyBudget: '每日预算（US$）', maxAttempts: '每条最多模型尝试次数（0 为不限制）',
    budgetSettingsNote: '确认启用前，模型与搜索各最多5次试运行调用。关闭额度限制后仍会统计并保留所有调用 token 与估算费用。',
    saveSettings: '保存运行设置', settingsSaved: '运行设置已保存',
    accessHead: '把 Agent 接进来', accessSub: '支持标准 OAuth 2.0 授权码与设备码授权（Device Code Flow），用公司 Google 账号登录确认，无需复制长期密钥。',
    openDeviceBtn: '输入验证码授权 ↗',
    accessNote: '安全边界：外部 Agent 仅能读取、补录线索或起草草稿；批准新信源、确认预算与博客发布仍只允许网页本人操作。',
    copyBtn: '一键复制', copiedNotice: '已复制到剪贴板',
    mcpEndpoint: 'MCP 地址',
    tabDevice: '设备码授权', tabClaude: 'Claude Code', tabCodex: 'Codex', tabOther: 'ChatGPT / 其他',
    deviceStep1: '在支持设备码授权（Device Code Flow）的客户端或 Agent 发起连接，取得 8 位验证码（例如 ABCD-EFGH）。',
    deviceStep2: '打开下面的设备授权网址，用公司 Google 账号登录，输入验证码，核对客户端后点击「允许连接」。',
    deviceUrlLbl: '设备授权网址',
    deviceStep3: '回到客户端，它会自动拿到授权。验证码 10 分钟内有效，无需复制任何密钥。',
    devicePromptLbl: '给通用 Agent（如云电脑 Muse）的一句话接入提示',
    claudeStep1: '在终端运行：',
    claudeStep2: '打开 Claude Code，输入 /mcp，选 feedmob-intake，点登录（Authenticate），在浏览器用公司 Google 账号确认授权。',
    codexStep1: '添加并登录：',
    codexStep2: '浏览器会自动打开授权页，用公司 Google 账号登录后点击「同意并授权」。',
    otherStep1: '在 ChatGPT 自定义连接器或其他支持 Streamable HTTP + OAuth 的客户端中填入上方 MCP 地址，认证选 OAuth（客户端 ID 和密钥留空）。',
    tokensListTitle: '已授权客户端列表',
    tokensListSub: '统一管理所有已授权的客户端会话，可随时一键撤销。',
    tokensSummary: (active, total) => `有效 ${active} · 总计 ${total}`,
    thClient: '客户端', thType: '授权方式', thOwner: '授权人', thScope: '权限', thAction: '操作',
    typeOauth: 'OAuth 授权', typeOauthRefresh: 'OAuth 刷新令牌', typeApi: '旧版静态令牌',
    scopeWrite: '读取与编辑', scopeRead: '只读', keyRevoked: '已撤销', keyActive: '有效', revoke: '撤销',
    emptyKeys: '尚无已授权的客户端。按上方方式接入后，记录会显示在这里。',
    auditHead: '修改记录', auditSub: '保留每次内容、来源及配置变更的操作人和数据版本。',
    thActor: '操作人', thVerb: '动作', thSnapshot: '版本快照', viewSnapshot: '查看快照', emptyAudit: '暂无修改记录。',
    taskQueued: id => `任务已排队，可在采集记录查看结果。任务编号：${id}`,
    importTitle: '补录原文链接', importUrl: '公开原文链接',
    editSourceTitle: '编辑信息来源', addSourceTitle: '提议信息来源',
    srcName: '来源名称', srcUrl: 'RSS、栏目或版本记录地址', srcMode: '采集方式', srcReason: '推荐理由与覆盖范围',
    srcSaved: '来源已保存；新增或改变地址的来源需要批准后启用。',
    editPostTitle: '编辑博客文章', newPostTitle: '新建博客草稿',
    postSlug: 'URL Slug（仅小写字母、数字和短横线）', postSlugHelp: '例如：agentic-ads-2026-landscape',
    postTitleZh: '中文标题', postTitleEn: 'English Title', postCat: '分类',
    postExcerptZh: '中文导语 / 摘要', postExcerptEn: 'English Excerpt',
    postBodyZh: '中文正文（Markdown）', postBodyEn: 'English Body (Markdown)',
    postPlayers: '涉及玩家（英文逗号分隔）', postTags: '标签（英文逗号分隔）',
    postSources: '引用选题 ID（英文逗号分隔）', postAuthor: '署名作者', postMinutes: '预计阅读分钟',
    postFeatured: '设为首页主推文章',
    postUpdated: '文章已更新', postCreated: '文章草稿已创建，审阅后可点击发布。',
    draftCreated: t => `已生成博客草稿：${t}。可在“博客成稿”中编辑发布。`,
    noCandidatesForDraft: '暂无候选选题可用于起草',
    draftBatchCreated: (n, t) => `已从最新 ${n} 条候选生成草稿：${t}`,
    editItemTitle: '编辑选题', itemTitle: '原文标题', itemSumZh: '中文摘要', itemSumEn: 'English summary',
    itemAngleZh: '中文选题理由', itemAngleEn: 'Editorial angle', itemStatus: '状态',
    itemSaved: '选题已保存，后续自动采集不会覆盖本次编辑。',
    itemRetried: '条目已排队重新处理，调用仍受预算限制。',
    actionSaved: '操作已保存',
    createKeyTitle: '生成一次性授权码', clientName: '客户端名称，例如 Muse',
    keyOnceBanner: '一次性授权码已生成（5 分钟内有效，用完即失效）', keyHideBtn: '关闭', keyRevokedNotice: '授权已撤销',
    exportedNotice: '数据已导出',
    gsiError: 'Google 登录组件未加载，请检查网络后刷新。',
    devNote: '开发环境：仅本机可使用开发登录。',
    noAuthConfig: 'Google 登录尚未配置，请联系管理员。',
  },
  en: {
    pageTitle: 'Control Panel · Agentic Ads Insights · FeedMob',
    loginTitle: 'Agentic Ads Insights · Control Panel',
    loginDesc: 'Turn industry shifts into source-grounded topics and publish briefings to the blog.',
    devLogin: 'Local Dev Sign-In',
    backBlog: '← Back to Blog',
    siteName: 'Agentic Ads Insights',
    sidebarSub: 'Control Panel · Admin',
    navItems: 'Topics Pool', navPosts: 'Blog Posts', navSources: 'Sources', navRuns: 'Collection Runs',
    navSettings: 'Settings', navAccess: 'Access & MCP', navAudit: 'Audit Log',
    viewBlog: 'Open Blog ↗', topBlog: 'Blog ↗', logout: 'Sign Out', refresh: 'Refresh',
    close: 'Close', save: 'Save', unknown: 'Unknown',
    schedOn: 'Scheduled collection active · BJT', schedOff: 'Schedule disabled',
    itemsHead: 'Discover Topics from Industry Shifts',
    itemsSub: 'AI automatically verifies, classifies, and summarizes leads into bilingual topics; human edits remain optional anytime.',
    importBtn: 'Import URL', exportBtn: 'Export JSON', pilotBtn: 'Pilot 5 Items', pilotExhausted: 'Trial Quota Used', verifyNowBtn: 'Run AI Classify & Verify',
    pilotTitle: 'Configure pricing and confirm budget first',
    statCand: 'Candidates', statNeedVer: 'Pending AI Check', statAppSrc: 'Approved Sources', statCost: 'Est. Spend US$',
    unpricedSuffix: n => ` (${n} unpriced calls)`,
    budgetNote: 'Once active, AI automatically classifies and verifies leads without manual approval. Up to 5 trial calls per service before confirmation.',
    searchPlaceholder: 'Search title, summary, or players', allCats: 'All Categories', allStatuses: 'All Statuses',
    normalRecords: 'Active Records', trash: 'Trash', filterBtn: 'Filter', uncategorized: 'Uncategorized',
    publishedLbl: 'Published', collectedLbl: 'Collected', maturityLbl: 'Maturity',
    noSummary: 'No summary yet. Check run logs or model configuration.',
    angleLbl: 'Editorial Angle', otherDetails: 'Chinese Content & Evidence', noAltSummary: 'No Chinese summary yet', noEvidence: 'No verbatim evidence yet',
    restore: 'Restore', edit: 'Edit', aiArticleBtn: 'AI Deep Write', aiArticleSelected: n => `AI Deep Write (${n} selected)`, draftPost: 'Template Draft', retry: 'Retry', toTrash: 'Move to Trash', history: 'History',
    aiArticleModalTitle: n => `AI Deep Article (${n} selected item${n > 1 ? 's' : ''})`, aiArticleTitleHint: 'Custom headline (optional; leave blank for AI-generated title)', aiArticleAutoPub: 'Auto-publish to blog when done (uncheck to save as draft)', aiArticleQueued: id => `AI article job queued (${id}). Check Blog Posts in ~30–60s.`,
    pickForArticle: 'Select for multi-source AI article',
    emptyTrash: 'Trash is empty', emptyItems: 'No matching topics',
    emptyItemsDesc: 'Approve sources and run collection, or import a primary URL. Model-grounded candidates will appear here.',
    pageInfo: (total, start, end) => `${total} total · showing ${start}–${end}`,
    prev: 'Previous', next: 'Next',
    postsHead: 'Edit & Publish Blog Briefings',
    postsSub: 'Draft articles from grounded signals, review bilingual copy, and publish to the blog.',
    newPost: 'New Post', draftRecent: 'Template Draft', generateBriefing: 'Generate AI Briefing Now',
    postsNote: 'The built-in LLM summarizes newly grounded signals into daily briefings on schedule; published posts appear on <a href="/" target="_blank" rel="noopener noreferrer">Blog Home</a>.',
    viewNormalPosts: 'View Active Posts', viewTrash: 'View Trash',
    featuredTag: 'Featured', citedCount: n => `${n} cited signals`, noExcerpt: 'No English excerpt yet',
    authorLbl: 'Author', unpublished: 'Unpublished', updatedLbl: 'Updated',
    publishBtn: 'Publish', unpublishBtn: 'Unpublish', archiveBtn: 'Archive',
    emptyPosts: 'No blog posts match this filter', emptyPostsDesc: 'Create a new post or draft one from verified candidates.',
    sourcesHead: 'Monitored Sources',
    sourcesSub: 'New sources proposed by agents stay pending until approved by the designated reviewer.',
    addSource: 'Propose Source', discoverBtn: 'Discover Sources',
    approverNote: e => `Designated approver: ${e}. Changing URL or mode resets status to Pending Approval.`,
    allSources: 'All Sources', viewNormalSources: 'View Active Sources',
    lastSuccess: 'Last collected',
    lastItemAt: 'Last new item',
    noItemsYet: 'No items yet',
    itemsCountSuffix: n => ` (${n} items)`,
    approve: 'Approve', reject: 'Reject', resubmit: 'Resubmit', pause: 'Pause',
    emptySources: 'No sources match this filter', emptySourcesDesc: 'Switch status filters or propose a new official source.',
    runsHead: 'Collection & Discovery Runs', runsSub: 'Distinguishes empty runs, fetch failures, and budget waits.',
    runCollect: 'Run Collection', thTask: 'Task', thStatus: 'State', thTime: 'Time (BJT)', thResult: 'Result / Error',
    emptyRuns: 'No runs yet. Start with a 5-item pilot run.',
    usageTitle: 'API & Search Usage', usageSub: 'Estimates use configured vendor rates. Failed or unknown-token calls retain a cost reservation; vendor billing is authoritative.',
    thService: 'Service / Model', thCallState: 'State', thTokens: 'Input / Output tokens', thEstUsd: 'Est. US$', thWhen: 'Time',
    unpriced: 'Unpriced', emptyUsage: 'No model or search calls recorded yet.',
    thCalls: 'Calls', usageDetails: n => `Show the latest ${n} calls`, runsLimitNote: 'Showing the latest 50 runs.',
    revokeConfirm: 'The client loses access immediately and this cannot be undone. Revoke?',
    weekdayNone: 'Select at least one collection day.',
    settingsHead: 'Runtime Settings', settingsSub: 'Collection, discovery, and briefing run at specific Asia/Shanghai (BJT) clock times (not hour intervals).',
    secCollection: 'Collection Schedule', chkCollection: 'Enable scheduled collection', colTime: 'Daily run time (BJT)', colTimeHelp: 'Runs once per selected day at this Beijing time.',
    colWeekdays: 'Collection days', colWeekdaysHelp: 'Tick the days collection should run.', maxItems: 'Max items per run (0 = unlimited)',
    secDiscovery: 'Source Discovery', chkDiscovery: 'Enable scheduled discovery', discFreq: 'Frequency',
    discWeekday: 'Weekly run day (when set to Weekly)', discTime: 'Run time (BJT)', discTimeHelp: 'Runs once per scheduled day at this exact Beijing time.', discMaxSearch: 'Max searches per run', discMaxProp: 'Max source proposals per run',
    discQueries: 'Search queries (one per line)', discNote: 'Runs up to the smaller of max searches and query count; proposed sources require approval before collection.',
    secBriefing: 'Daily AI Briefing', chkBriefing: 'Enable daily LLM briefing generation', chkBriefingAutoPub: 'Auto-publish generated briefings to the blog (uncheck to save as draft)',
    briefTime: 'Daily summary time (BJT)', briefNote: 'Runs once daily at the scheduled BJT time, summarizing newly grounded signals into a bilingual post; skips if no new candidates.',
    secBudget: 'Budget & Retries', chkBudget: 'Trial verified — enable production runs', chkBudgetLimit: 'Enforce daily spend cap (uncheck for unlimited runs, still logs usage)', dailyBudget: 'Daily budget (US$)', maxAttempts: 'Max model attempts per item (0 = unlimited)',
    budgetSettingsNote: 'Before confirmation, model and search are each capped at 5 trial calls. Even when the daily cap is disabled, token usage and estimates remain logged.',
    saveSettings: 'Save Settings', settingsSaved: 'Settings saved',
    accessHead: 'Connect Your Agent', accessSub: 'Supports standard OAuth 2.0 Authorization Code & Device Code Flow—sign in with your FeedMob Google account with no static keys.',
    openDeviceBtn: 'Authorize Device Code ↗',
    accessNote: 'Safety boundary: External agents can read, ingest leads, and draft posts; approving sources, confirming budget, and publishing remain human-only in the web panel.',
    copyBtn: 'Copy', copiedNotice: 'Copied to clipboard',
    mcpEndpoint: 'MCP URL',
    tabDevice: 'Device Code', tabClaude: 'Claude Code', tabCodex: 'Codex', tabOther: 'ChatGPT / Other',
    deviceStep1: 'Start connection from any Device Code Flow client or agent to get an 8-character verification code (e.g. ABCD-EFGH).',
    deviceStep2: 'Open the device authorization URL below, sign in with your FeedMob Google account, enter the code, verify the client, and click Allow.',
    deviceUrlLbl: 'Device Authorization URL',
    deviceStep3: 'Return to your client—it receives access automatically. Codes expire after 10 minutes; no secrets to copy.',
    devicePromptLbl: 'Short prompt for general agents (e.g. Muse on cloud desktop)',
    claudeStep1: 'Run in terminal:',
    claudeStep2: 'Open Claude Code, run /mcp, pick feedmob-intake, click Authenticate, and approve in the browser.',
    codexStep1: 'Add and sign in:',
    codexStep2: 'Your browser opens the consent page—sign in with FeedMob Google and click Authorize.',
    otherStep1: 'Enter the MCP URL above in ChatGPT Custom Connectors or any Streamable HTTP + OAuth client, select OAuth, and leave client ID/secret blank.',
    tokensListTitle: 'Authorized Clients',
    tokensListSub: 'Manage and revoke any authorized client session anytime.',
    tokensSummary: (active, total) => `${active} active · ${total} total`,
    thClient: 'Client', thType: 'Auth Type', thOwner: 'Authorized By', thScope: 'Scope', thAction: 'Actions',
    typeOauth: 'OAuth Session', typeOauthRefresh: 'OAuth Refresh', typeApi: 'Legacy Static Token',
    scopeWrite: 'Read & Write', scopeRead: 'Read-only', keyRevoked: 'Revoked', keyActive: 'Active', revoke: 'Revoke',
    emptyKeys: 'No authorized clients yet. Connect above to see them listed here.',
    auditHead: 'Audit Log', auditSub: 'Tracks actor and version snapshots for every content, source, and settings change.',
    thActor: 'Actor', thVerb: 'Action', thSnapshot: 'Snapshot', viewSnapshot: 'View snapshot', emptyAudit: 'No audit entries yet.',
    taskQueued: id => `Job queued. Check Collection Runs for status. ID: ${id}`,
    importTitle: 'Import Public URL', importUrl: 'Public Article URL',
    editSourceTitle: 'Edit Source', addSourceTitle: 'Propose Source',
    srcName: 'Source Name', srcUrl: 'RSS, Section, or Release URL', srcMode: 'Mode', srcReason: 'Rationale & Coverage',
    srcSaved: 'Source saved; new or edited URLs require approval before collection.',
    editPostTitle: 'Edit Blog Post', newPostTitle: 'New Blog Draft',
    postSlug: 'URL Slug (lowercase letters, digits, hyphens)', postSlugHelp: 'e.g. agentic-ads-2026-landscape',
    postTitleZh: 'Chinese Title', postTitleEn: 'English Title', postCat: 'Category',
    postExcerptZh: 'Chinese Excerpt', postExcerptEn: 'English Excerpt',
    postBodyZh: 'Chinese Body (Markdown)', postBodyEn: 'English Body (Markdown)',
    postPlayers: 'Players (comma-separated)', postTags: 'Tags (comma-separated)',
    postSources: 'Cited Item IDs (comma-separated)', postAuthor: 'Author', postMinutes: 'Reading Minutes',
    postFeatured: 'Feature on Blog Homepage',
    postUpdated: 'Post updated', postCreated: 'Draft created. Review and click Publish when ready.',
    draftCreated: t => `Draft created: ${t}. Review and publish under Blog Posts.`,
    noCandidatesForDraft: 'No candidate items available for drafting',
    draftBatchCreated: (n, t) => `Drafted from latest ${n} candidates: ${t}`,
    editItemTitle: 'Edit Topic', itemTitle: 'Original Title', itemSumZh: 'Chinese Summary', itemSumEn: 'English Summary',
    itemAngleZh: 'Chinese Editorial Angle', itemAngleEn: 'English Editorial Angle', itemStatus: 'Status',
    itemSaved: 'Topic saved; future auto-collection will not overwrite manual edits.',
    itemRetried: 'Item queued for reprocessing (subject to budget).',
    actionSaved: 'Action saved',
    createKeyTitle: 'Generate One-Time Auth Code', clientName: 'Client name, e.g. Muse',
    keyOnceBanner: 'One-time authorization code ready (valid 5 min, single use)', keyHideBtn: 'Close', keyRevokedNotice: 'Session revoked',
    exportedNotice: 'Data exported',
    gsiError: 'Google Sign-In failed to load. Check network and refresh.',
    devNote: 'Development mode: local dev sign-in available on localhost only.',
    noAuthConfig: 'Google Sign-In is not configured. Contact administrator.',
  },
};

let lang = localStorage.getItem('blog_lang') === 'en' ? 'en' : 'zh';
const t = (key, ...args) => {
  const val = UI[lang][key];
  return typeof val === 'function' ? val(...args) : (val ?? key);
};
const lbl = k => LABELS[lang][k] || k;
const categories = ['platform', 'protocol', 'buy_sell_agent', 'mcp_tools', 'market_map'];
const postCategories = ['briefing', ...categories];
const tag = x => `<span class="tag ${esc(x)}">${esc(lbl(x) || x)}</span>`;
const date = v => v ? new Date(v).toLocaleString(lang === 'en' ? 'en-US' : 'zh-CN', { timeZone: 'Asia/Shanghai', hour12: false }) : t('unknown');
const RUN_KIND = { zh: { briefing: '每日 AI 简报', performance: '文章效果取数', rivals: '竞争对手读取' }, en: { briefing: 'Daily AI Brief', performance: 'Article performance', rivals: 'Competitor check' } };
const runKind = k => RUN_KIND[lang][k] || lbl(k) || k;
const RESULT_KEYS = {
  zh: { new_lines: '新入库', candidate: '候选', dismissed: '略过', model_failed: '模型处理失败', fetch_failed: '原文抓取失败', source_failed: '来源访问失败', skipped: '跳过', searches: '搜索', proposals: '新来源建议', nothing: '没有新内容', today: '今天已生成过，跳过', noCand: '没有新的候选选题，跳过', generated: '已生成成稿', cited: n => `引用 ${n} 条`, view: '查看', searched: '同题搜索', search_failed: '搜索失败', exposure_rows: 'Google 展示记录', inspected: '收录检查', search_console_failed: 'Search Console 失败' },
  en: { new_lines: 'New', candidate: 'Candidates', dismissed: 'Dismissed', model_failed: 'Model failed', fetch_failed: 'Fetch failed', source_failed: 'Source failed', skipped: 'Skipped', searches: 'Searches', proposals: 'Proposals', nothing: 'No new content', today: 'Already generated today; skipped', noCand: 'No new candidates; skipped', generated: 'Post generated', cited: n => `${n} cited`, view: 'View', searched: 'Searched', search_failed: 'Search failed', exposure_rows: 'Google impression rows', inspected: 'Inspected', search_console_failed: 'Search Console failed' },
};
function runResult(r) {
  if (r.error) return `<span class="run-error">${esc(r.error)}</span>`;
  const res = r.result || {}, L = RESULT_KEYS[lang];
  if ('generated' in res) {
    if (!res.generated) return esc(res.skipped_reason === 'already_generated_today' ? L.today : res.skipped_reason === 'no_new_candidates' ? L.noCand : (res.skipped_reason || '—'));
    const link = res.slug ? (res.status === 'published' ? ` · <a href="/post/${esc(res.slug)}" target="_blank" rel="noopener noreferrer">${esc(L.view)} ↗</a>` : ` · <a href="#posts">${esc(L.view)}</a>`) : '';
    return `${esc(L.generated)}（${esc(lbl(res.status) || res.status || '')}）· ${esc(L.cited(res.cited || 0))}${link}`;
  }
  const parts = Object.entries(res).filter(([k, v]) => typeof v === 'number' && (v || k === 'new_lines'));
  if (!parts.length) return '—';
  if (parts.length === 1 && parts[0][0] === 'new_lines' && !parts[0][1]) return esc(L.nothing);
  return parts.map(([k, v]) => `<span class="${/failed/.test(k) ? 'run-error' : ''}">${esc(L[k] || k)} ${v}${res[k.replace('failed', 'error')] && /failed/.test(k) ? `（${esc(res[k.replace('failed', 'error')])}）` : ''}</span>`).join(' · ');
}
const isDailyPost = p => p.category === 'briefing' && /daily/i.test(p.author_name || '');
const postKindTag = p => isDailyPost(p) ? `<span class="tag daily">${esc(lang === 'en' ? 'Daily Brief' : '每日简报')}</span>` : tag(p.category);
const options = (values, current, empty = '') => `${empty ? `<option value="">${esc(empty)}</option>` : ''}${values.map(v => `<option value="${esc(v)}" ${v === current ? 'selected' : ''}>${esc(lbl(v))}</option>`).join('')}`;

let me, settings, rows = [], sourceRows = [], postRows = [], offset = 0, total = 0;
let selectedItems = new Set();
let filter = { q: '', category: '', status: 'candidate', deleted: false }, sourceStatus = '', sourceDeleted = false, postStatus = '', postDeleted = false;
let formHandler, loginConfig;

function notice(text, error = false) { const n = $('#notice'); n.textContent = text; n.classList.toggle('error', error); n.hidden = false; }
async function api(path, method = 'GET', body) {
  const r = await fetch('/api/v1' + path, { method, headers: { 'Content-Type': 'application/json', ...(me ? { 'X-CSRF-Token': me.csrf } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) });
  let data;
  try { data = await r.json(); } catch { data = { detail: `${r.status} ${r.statusText || ''}`.trim() }; }
  if (!r.ok) { if (r.status === 401) { $('#workspace').hidden = true; $('#login').hidden = false; } throw Error(typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)); }
  return data;
}
function heading(title, description, actions = '') { return `<div class="page-heading"><div><h1>${title}</h1><p class="muted">${description}</p></div><div class="actions">${actions}</div></div>`; }
function button(action, text, id = '', kind = 'quiet') { return `<button class="${kind}" data-action="${action}" data-id="${esc(id)}">${text}</button>`; }
function field(name, label, value = '', type = 'text', help = '') { return `<label class="field">${label}<input name="${name}" type="${type}" value="${esc(value)}">${help ? `<small>${help}</small>` : ''}</label>`; }
function area(name, label, value = '') { return `<label class="field">${label}<textarea name="${name}">${esc(value)}</textarea></label>`; }
function select(name, label, values, value) { return `<label class="field">${label}<select name="${name}">${options(values, value)}</select></label>`; }
function modal(title, fields, handler) { $('#editor-title').textContent = title; $('#editor-fields').innerHTML = fields; formHandler = handler; $('#editor').showModal(); }
$('#close-editor').onclick = () => $('#editor').close();
$('#editor-form').onsubmit = async e => { e.preventDefault(); const b = e.target.querySelector('[type=submit]'); b.disabled = true; try { const reload = await formHandler(new FormData(e.target)); $('#editor').close(); if (reload !== false) await load(); } catch (err) { notice(err.message, true); } finally { b.disabled = false; } };
function view() { return location.hash.slice(1).split('/')[0] || 'items'; }

function renderChrome() {
  document.documentElement.lang = lang === 'en' ? 'en' : 'zh-CN';
  document.title = t('pageTitle');
  $('#login-title').textContent = t('loginTitle');
  $('#login-desc').textContent = t('loginDesc');
  $('#dev-login').textContent = t('devLogin');
  $('#login-back-blog').textContent = t('backBlog');
  $('#sidebar-name').textContent = t('siteName');
  $('#sidebar-sub').textContent = t('sidebarSub');
  const navMap = { items: 'navItems', posts: 'navPosts', sources: 'navSources', runs: 'navRuns', settings: 'navSettings', access: 'navAccess', audit: 'navAudit' };
  document.querySelectorAll('[data-view]').forEach(a => { const s = a.querySelector('.nav-label'); if (s) s.textContent = { performance: performanceTitle, competitors: competitorsTitle }[a.dataset.view]?.(lang) || t(navMap[a.dataset.view]); });
  $('#sidebar-blog-link').textContent = t('viewBlog');
  $('#topbar-blog-link').textContent = t('topBlog');
  $('#logout').textContent = t('logout');
  $('#refresh').textContent = t('refresh');
  $('#close-editor').textContent = t('close');
  $('#save-editor').textContent = t('save');
  const langTxt = lang === 'zh' ? 'EN / 中文' : '中文 / EN';
  $('#lang-toggle').textContent = langTxt;
  $('#login-lang-toggle').textContent = langTxt;
  if (settings) $('#schedule-label').textContent = settings.collection_enabled ? t('schedOn') : t('schedOff');
}

async function refreshContext() {
  const [s, c] = await Promise.all([api('/stats'), api('/settings')]); settings = c;
  $('#count-items').textContent = s.items; $('#count-pending').textContent = s.pending_sources || ''; $('#count-posts').textContent = s.published_posts || '';
  $('#schedule-label').textContent = c.collection_enabled ? t('schedOn') : t('schedOff');
  return s;
}
async function load() {
  try {
    renderChrome();
    const v = view(), names = { items: t('navItems'), posts: t('navPosts'), sources: t('navSources'), runs: t('navRuns'), settings: t('navSettings'), access: t('navAccess'), audit: t('navAudit'), performance: performanceTitle(lang), competitors: competitorsTitle(lang) };
    $('#breadcrumb').textContent = names[v] || t('navItems');
    document.querySelectorAll('[data-view]').forEach(a => a.classList.toggle('active', a.dataset.view === v));
    const stats = await refreshContext();
    if (v === 'posts') await postsView();
    else if (v === 'sources') await sourcesView();
    else if (v === 'runs') await runsView();
    else if (v === 'settings') settingsView();
    else if (v === 'access') await accessView();
    else if (v === 'audit') await auditView();
    else if (v === 'performance' || v === 'competitors') await performanceView({ page: v, lang, api, esc, root: $('#content'), heading, slug: v === 'performance' ? decodeURIComponent(location.hash.split('/')[1] || '') : '', rerender: load });
    else await itemsView(stats);
  } catch (e) { notice(e.message, true); }
}

async function itemsView(s) {
  const query = new URLSearchParams({ q: filter.q, category: filter.category, status: filter.status, deleted: filter.deleted, limit: 25, offset });
  for (const [k, v] of [...query]) if (v === '') query.delete(k);
  const result = await api('/items?' + query); rows = result.items; total = result.total;
  const pilotLabel = !settings.budget_confirmed && s.trial_remaining.model === 0 ? t('pilotExhausted') : t('pilotBtn');
  const batchBtn = settings.budget_confirmed ? `<button id="ai-batch-btn" class="" data-action="ai-article-batch" ${selectedItems.size ? '' : 'hidden'}>${esc(t('aiArticleSelected', selectedItems.size))}</button>` : '';
  $('#content').innerHTML = heading(t('itemsHead'), t('itemsSub'), batchBtn + ((s.by_status.needs_verification || 0) > 0 && settings.budget_confirmed ? button('collect', t('verifyNowBtn'), '', '') : '') + button('import', t('importBtn')) + button('export', t('exportBtn')) + button('pilot', pilotLabel, '', '')) +
    `<div class="coverage-bar"><span><strong>${s.by_status.candidate || 0}</strong>${esc(t('statCand'))}</span><span><strong>${s.by_status.needs_verification || 0}</strong>${esc(t('statNeedVer'))}</span><span><strong>${s.approved_sources}</strong>${esc(t('statAppSrc'))}</span><span>${esc(t('statCost'))} ${Number(s.estimated_usd).toFixed(4)}${s.unpriced_calls ? esc(t('unpricedSuffix', s.unpriced_calls)) : ''}</span></div>` +
    (!settings.budget_confirmed ? `<div class="note">${esc(t('budgetNote'))}</div>` : '') +
    `<form id="filters" class="filters"><input aria-label="${esc(t('searchPlaceholder'))}" name="q" placeholder="${esc(t('searchPlaceholder'))}" value="${esc(filter.q)}"><select name="category" aria-label="${esc(t('allCats'))}">${options(categories, filter.category, t('allCats'))}</select><select name="status" aria-label="${esc(t('allStatuses'))}">${options(['candidate', 'needs_verification', 'dismissed', 'archived'], filter.status, t('allStatuses'))}</select><select name="deleted" aria-label="${esc(t('trash'))}"><option value="false" ${!filter.deleted ? 'selected' : ''}>${esc(t('normalRecords'))}</option><option value="true" ${filter.deleted ? 'selected' : ''}>${esc(t('trash'))}</option></select><button>${esc(t('filterBtn'))}</button></form>` +
    `<div class="panel">${rows.length ? rows.map(i => {
      const mainSum = lang === 'en' ? (i.summary_en || i.summary_zh) : (i.summary_zh || i.summary_en);
      const mainAngle = lang === 'en' ? (i.angle_en || i.angle_zh) : (i.angle_zh || i.angle_en);
      const altSum = lang === 'en' ? i.summary_zh : i.summary_en;
      const altAngle = lang === 'en' ? i.angle_zh : i.angle_en;
      const picker = !i.deleted_at && i.status === 'candidate' && settings.budget_confirmed ? `<input type="checkbox" class="item-pick" data-pick="${esc(i.id)}" title="${esc(t('pickForArticle'))}" ${selectedItems.has(i.id) ? 'checked' : ''}>` : '';
      return `<article class="item-row"><div><div class="row-meta">${picker}${tag(i.category || t('uncategorized'))}${tag(i.status)}<span>${esc(t('publishedLbl'))} ${i.published_at ? date(i.published_at) : esc(i.published_date || t('unknown'))}</span></div><h2><a href="${esc(i.url)}" target="_blank" rel="noopener noreferrer">${esc(i.title)}</a></h2><p>${esc(mainSum || t('noSummary'))}</p>${mainAngle ? `<p><strong>${esc(t('angleLbl'))}</strong> ${esc(mainAngle)}</p>` : ''}<div class="row-meta"><span>${esc(lbl(i.verification) || i.verification)}</span><span>${esc(t('collectedLbl'))} ${date(i.collected_at)}</span>${i.maturity ? `<span>${esc(t('maturityLbl'))} ${esc(lbl(i.maturity) || i.maturity)}</span>` : ''}</div><details><summary>${esc(t('otherDetails'))}</summary><p>${esc(altSum || t('noAltSummary'))}</p><p>${esc(altAngle || '')}</p><div class="evidence">${esc(i.evidence || t('noEvidence'))}</div><p class="muted">${esc(i.processing_error || '')}</p></details></div><div class="row-actions">${i.deleted_at ? button('restore-item', t('restore'), i.id) : button('edit-item', t('edit'), i.id) + (i.status === 'candidate' ? (settings.budget_confirmed ? button('ai-article-item', t('aiArticleBtn'), i.id, '') : '') + button('draft-item', t('draftPost'), i.id) : '') + (i.processing_error && !i.manually_edited ? button('retry-item', t('retry'), i.id) : '') + button('delete-item', t('toTrash'), i.id, 'danger')}${button('item-history', t('history'), i.id)}</div></article>`;
    }).join('') : `<div class="empty"><h2>${esc(filter.deleted ? t('emptyTrash') : t('emptyItems'))}</h2><p>${esc(t('emptyItemsDesc'))}</p>${button('import', t('importBtn'), '', '')}</div>`}</div>` +
    `<div class="pagination"><span class="muted">${esc(t('pageInfo', total, total ? offset + 1 : 0, Math.min(offset + 25, total)))}</span><div class="actions">${button('prev', t('prev'))}${button('next', t('next'))}</div></div>`;
  const pilotButton = document.querySelector('[data-action=pilot]'); if (pilotButton && !settings.budget_confirmed && s.trial_remaining.model === 0) { pilotButton.disabled = true; pilotButton.title = t('pilotTitle'); }
  document.querySelectorAll('.item-pick').forEach(cb => cb.onchange = e => {
    const pid = e.target.dataset.pick;
    if (e.target.checked) selectedItems.add(pid); else selectedItems.delete(pid);
    const btn = $('#ai-batch-btn');
    if (btn) { btn.hidden = selectedItems.size === 0; btn.textContent = t('aiArticleSelected', selectedItems.size); }
  });
  $('#filters').onsubmit = e => { e.preventDefault(); const f = new FormData(e.target); filter = { q: f.get('q'), category: f.get('category'), status: f.get('status'), deleted: f.get('deleted') === 'true' }; offset = 0; load(); };
}

async function postsView() {
  const res = await api('/posts?deleted=' + postDeleted + (postStatus ? '&status=' + postStatus : '')); postRows = res.posts;
  $('#content').innerHTML = heading(t('postsHead'), t('postsSub'), button('briefing', t('generateBriefing'), '', '') + button('add-post', t('newPost')) + button('draft-recent', t('draftRecent'))) +
    `<div class="note">${t('postsNote')}</div>` +
    `<div class="filters"><select id="post-status" aria-label="${esc(t('allStatuses'))}">${options(['draft', 'published', 'archived'], postStatus, t('allStatuses'))}</select>${button('toggle-post-trash', postDeleted ? t('viewNormalPosts') : t('viewTrash'))}</div>` +
    `<div class="panel">${postRows.length ? postRows.map(p => {
      const pTitle = lang === 'en' ? (p.title_en || p.title) : p.title;
      const pExcerpt = lang === 'en' ? (p.excerpt_en || p.excerpt) : p.excerpt;
      return `<article class="item-row"><div><div class="row-meta">${tag(p.status)}${postKindTag(p)}${p.featured ? `<span class="tag approved">${esc(t('featuredTag'))}</span>` : ''}<span>/post/${esc(p.slug)}</span><span>${esc(t('citedCount', (p.source_item_ids || []).length))}</span></div><h2>${p.status === 'published' ? `<a href="/post/${esc(p.slug)}" target="_blank" rel="noopener noreferrer">${esc(pTitle)}</a>` : esc(pTitle)}</h2><p>${esc(pExcerpt || t('noExcerpt'))}</p><div class="row-meta"><span>${esc(t('authorLbl'))} ${esc(p.author_name)}</span><span>${esc(t('publishedLbl'))} ${p.published_at ? date(p.published_at) : esc(t('unpublished'))}</span><span>${esc(t('updatedLbl'))} ${date(p.updated_at)}</span></div></div><div class="row-actions">${p.deleted_at ? button('restore-post', t('restore'), p.id) : button('edit-post', t('edit'), p.id) + (p.status !== 'published' ? button('publish-post', t('publishBtn'), p.id, '') : button('unpublish-post', t('unpublishBtn'), p.id)) + (p.status !== 'archived' ? button('archive-post', t('archiveBtn'), p.id) : '') + button('delete-post', t('toTrash'), p.id, 'danger')}${button('post-history', t('history'), p.id)}</div></article>`;
    }).join('') : `<div class="empty"><h2>${esc(t('emptyPosts'))}</h2><p>${esc(t('emptyPostsDesc'))}</p></div>`}</div>`;
  $('#post-status').onchange = e => { postStatus = e.target.value; load(); };
}

async function sourcesView() {
  sourceRows = await api('/sources?deleted=' + sourceDeleted + (sourceStatus ? '&status=' + sourceStatus : ''));
  $('#content').innerHTML = heading(t('sourcesHead'), t('sourcesSub'), button('add-source', t('addSource'), '', '') + button('discover', t('discoverBtn'))) +
    `<div class="note">${esc(t('approverNote', settings.capabilities.approver_email))}</div>` +
    `<div class="filters"><select id="source-status" aria-label="${esc(t('allSources'))}">${options(['proposed', 'approved', 'rejected', 'paused'], sourceStatus, t('allSources'))}</select>${button('toggle-source-trash', sourceDeleted ? t('viewNormalSources') : t('viewTrash'))}</div><div class="panel">${sourceRows.length ? sourceRows.map(s => `<article class="item-row"><div><div class="row-meta">${tag(s.status)}${tag(s.mode)}<span>${esc(s.channel)}</span></div><h2>${esc(s.name)}</h2><a href="${esc(s.url)}" target="_blank" rel="noopener noreferrer">${esc(s.url)}</a><p>${esc(s.reason)}</p><div class="row-meta"><span>${esc(t('lastSuccess'))} ${date(s.last_success_at)}</span><span>${esc(t('lastItemAt'))} ${s.last_item_at ? `${date(s.last_item_at)}${esc(t('itemsCountSuffix', s.item_count || 0))}` : esc(t('noItemsYet'))}</span>${s.last_error ? `<span>${esc(s.last_error)}</span>` : ''}</div></div><div class="row-actions">${s.deleted_at ? button('restore-source', t('restore'), s.id) : button('edit-source', t('edit'), s.id) + (me.can_approve ? (s.status === 'proposed' ? button('approve-source', t('approve'), s.id, '') + button('reject-source', t('reject'), s.id) : button('resubmit-source', t('resubmit'), s.id) + (s.status === 'approved' ? button('pause-source', t('pause'), s.id) : '')) : '') + button('delete-source', t('toTrash'), s.id, 'danger')}</div></article>`).join('') : `<div class="empty"><h2>${esc(t('emptySources'))}</h2><p>${esc(t('emptySourcesDesc'))}</p></div>`}</div>`;
  $('#source-status').onchange = e => { sourceStatus = e.target.value; load(); };
}

async function runsView() {
  const [runs, usage] = await Promise.all([api('/runs'), api('/usage')]);
  const usageSummary = Object.values(usage.reduce((acc, u) => {
    const key = `${u.kind} ${u.model || ''}`.trim();
    const row = acc[key] || (acc[key] = { key, calls: 0, input: 0, output: 0, usd: 0, unpriced: 0, uncertain: 0 });
    row.calls += 1; row.input += u.input_tokens || 0; row.output += u.output_tokens || 0;
    if (u.estimated_usd === null) row.unpriced += 1; else row.usd += Number(u.estimated_usd);
    if (u.state !== 'succeeded') row.uncertain += 1;
    return acc;
  }, {}));
  const num = n => Number(n).toLocaleString(lang === 'en' ? 'en-US' : 'zh-CN');
  $('#content').innerHTML = heading(t('runsHead'), t('runsSub'), button('collect', t('runCollect'), '', '') + button('discover', t('discoverBtn'))) +
    `<div class="panel table-wrap"><table><thead><tr><th>${esc(t('thTask'))}</th><th>${esc(t('thStatus'))}</th><th>${esc(t('thTime'))}</th><th>${esc(t('thResult'))}</th></tr></thead><tbody>${runs.map(r => `<tr><td>${esc(runKind(r.kind))}<br><small class="muted">${esc(r.id.slice(0, 8))}</small></td><td>${tag(r.state)}</td><td>${date(r.created_at)}</td><td>${runResult(r)}</td></tr>`).join('') || `<tr><td colspan="4">${esc(t('emptyRuns'))}</td></tr>`}</tbody></table></div>` +
    `<p class="muted" style="margin-top:8px;font-size:.85rem">${esc(t('runsLimitNote'))}</p>` +
    `<h2 style="margin-top:30px">${esc(t('usageTitle'))}</h2><p class="muted">${esc(t('usageSub'))}</p>` +
    `<div class="panel table-wrap"><table><thead><tr><th>${esc(t('thService'))}</th><th>${esc(t('thCalls'))}</th><th>${esc(t('thTokens'))}</th><th>${esc(t('thEstUsd'))}</th></tr></thead><tbody>${usageSummary.map(u => `<tr><td>${esc(u.key)}</td><td>${num(u.calls)}${u.uncertain ? ` <small class="muted">（${esc(lbl('uncertain'))} ${u.uncertain}）</small>` : ''}</td><td>${num(u.input)} / ${num(u.output)}</td><td>${u.usd.toFixed(4)}${u.unpriced ? ` <small class="muted">+ ${u.unpriced} ${esc(t('unpriced'))}</small>` : ''}</td></tr>`).join('') || `<tr><td colspan="4">${esc(t('emptyUsage'))}</td></tr>`}</tbody></table></div>` +
    (usage.length ? `<details class="usage-details"><summary>${esc(t('usageDetails', usage.length))}</summary><div class="panel table-wrap"><table><thead><tr><th>${esc(t('thService'))}</th><th>${esc(t('thCallState'))}</th><th>${esc(t('thTokens'))}</th><th>${esc(t('thEstUsd'))}</th><th>${esc(t('thWhen'))}</th></tr></thead><tbody>${usage.map(u => `<tr><td>${esc(u.kind)} ${esc(u.model)}</td><td>${esc(lbl(u.state) || u.state)}</td><td>${u.input_tokens ?? esc(t('unknown'))} / ${u.output_tokens ?? esc(t('unknown'))}</td><td>${u.estimated_usd === null ? esc(t('unpriced')) : Number(u.estimated_usd).toFixed(6)}</td><td>${date(u.created_at)}</td></tr>`).join('')}</tbody></table></div></details>` : '');
}

const pad2 = n => String(Number(n) || 0).padStart(2, '0');
function timeField(name, label, h, m, help = '') { return `<label class="field">${label}<input name="${name}" type="time" value="${pad2(h)}:${pad2(m)}" required>${help ? `<small>${help}</small>` : ''}</label>`; }
function weekdaySelect(name, label, current) {
  const names = lang === 'en' ? ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'] : ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];
  return `<label class="field">${label}<select name="${name}">${names.map((n, idx) => `<option value="${idx}" ${idx === Number(current) ? 'selected' : ''}>${esc(n)}</option>`).join('')}</select></label>`;
}
function weekdayChecks(name, label, current, help) {
  const names = lang === 'en' ? ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'] : ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];
  const on = new Set((current || []).map(Number));
  return `<fieldset class="field weekday-group"><legend>${label}</legend><div class="weekday-checks">${names.map((n, idx) => `<label><input type="checkbox" name="${name}" value="${idx}" ${on.has(idx) ? 'checked' : ''}>${esc(n)}</label>`).join('')}</div>${help ? `<small>${help}</small>` : ''}</fieldset>`;
}
function parseTime(v, fallbackH = 0, fallbackM = 0) { const [h, m] = String(v || '').split(':').map(Number); return Number.isInteger(h) && Number.isInteger(m) ? [h, m] : [fallbackH, fallbackM]; }
function numberField(name, label, min, max) { return `<label class="field">${label}<input name="${name}" type="number" min="${min}" max="${max}" step="${name === 'daily_budget_usd' ? '0.01' : '1'}" value="${esc(settings[name] ?? '')}"></label>`; }
function check(name, label) { return `<label class="field check"><input type="checkbox" name="${name}" ${settings[name] ? 'checked' : ''}>${label}</label>`; }
function settingsView() {
  $('#content').innerHTML = heading(t('settingsHead'), t('settingsSub')) +
    `<form id="settings-form"><section class="form-section"><h2>${esc(t('secCollection'))}</h2>${check('collection_enabled', t('chkCollection'))}<div class="form-grid">${timeField('collection_time', t('colTime'), settings.collection_hour, settings.collection_minute, t('colTimeHelp'))}${weekdayChecks('collection_weekdays', t('colWeekdays'), settings.collection_weekdays, t('colWeekdaysHelp'))}${numberField('max_items_per_run', t('maxItems'), 0, 5000)}</div></section>
    <section class="form-section"><h2>${esc(t('secDiscovery'))}</h2>${check('discovery_enabled', t('chkDiscovery'))}${select('discovery_frequency', t('discFreq'), ['weekly', 'weekdays', 'daily'], settings.discovery_frequency || 'weekly')}<div class="form-grid">${weekdaySelect('discovery_weekday', t('discWeekday'), settings.discovery_weekday)}${timeField('discovery_time', t('discTime'), settings.discovery_hour, settings.discovery_minute ?? 0, t('discTimeHelp'))}${numberField('discovery_max_searches', t('discMaxSearch'), 1, 100)}${numberField('discovery_max_proposals', t('discMaxProp'), 1, 100)}</div>${area('discovery_queries', t('discQueries'), settings.discovery_queries.join('\n'))}<p class="muted">${esc(t('discNote'))}</p></section>
    <section class="form-section"><h2>${esc(t('secBriefing'))}</h2>${check('briefing_enabled', t('chkBriefing'))}${check('briefing_auto_publish', t('chkBriefingAutoPub'))}<div class="form-grid">${timeField('briefing_time', t('briefTime'), settings.briefing_hour ?? 10, settings.briefing_minute ?? 0)}</div><p class="muted">${esc(t('briefNote'))}</p></section>
    <section class="form-section"><h2>${esc(t('secBudget'))}</h2>${check('budget_confirmed', t('chkBudget'))}${check('budget_limit_enabled', t('chkBudgetLimit'))}<div class="form-grid">${numberField('daily_budget_usd', t('dailyBudget'), 0.01, 1000)}${numberField('max_model_attempts', t('maxAttempts'), 0, 100)}</div><p class="muted">${esc(t('budgetSettingsNote'))}</p></section><button>${esc(t('saveSettings'))}</button></form>`;
  $('#settings-form').onsubmit = async e => {
    e.preventDefault(); const f = new FormData(e.target), data = {};
    for (const k of ['collection_enabled', 'discovery_enabled', 'briefing_enabled', 'briefing_auto_publish', 'budget_confirmed', 'budget_limit_enabled']) data[k] = f.get(k) === 'on';
    [data.collection_hour, data.collection_minute] = parseTime(f.get('collection_time'), settings.collection_hour, settings.collection_minute);
    [data.discovery_hour, data.discovery_minute] = parseTime(f.get('discovery_time'), settings.discovery_hour, settings.discovery_minute ?? 0);
    [data.briefing_hour, data.briefing_minute] = parseTime(f.get('briefing_time'), settings.briefing_hour ?? 10, settings.briefing_minute ?? 0);
    for (const k of ['max_items_per_run', 'discovery_weekday', 'discovery_max_searches', 'discovery_max_proposals', 'max_model_attempts']) data[k] = Number(f.get(k));
    data.discovery_frequency = f.get('discovery_frequency');
    data.daily_budget_usd = f.get('daily_budget_usd') ? Number(f.get('daily_budget_usd')) : null;
    data.collection_weekdays = f.getAll('collection_weekdays').map(Number); if (!data.collection_weekdays.length) { notice(t('weekdayNone'), true); return; } data.discovery_queries = f.get('discovery_queries').split('\n').map(x => x.trim()).filter(Boolean); data.version = settings.version;
    try { await api('/settings', 'PUT', data); notice(t('settingsSaved')); await load(); } catch (err) { notice(err.message, true); }
  };
}

const copyBlocks = new Map();
let accessTab = 'device';
function copyablePre(id, text) {
  copyBlocks.set(id, text);
  return `<div class="copy-block"><button type="button" class="quiet copy-btn" data-copy-id="${esc(id)}">${esc(t('copyBtn'))}</button><pre>${esc(text)}</pre></div>`;
}

function renderAccessTab(origin, mcpUrl, deviceUrl) {
  if (accessTab === 'claude') {
    return `<ol class="step-list"><li>${esc(t('claudeStep1'))}${copyablePre('claude-cmd', `claude mcp add --transport http feedmob-intake ${mcpUrl}`)}</li><li>${esc(t('claudeStep2'))}</li></ol>`;
  }
  if (accessTab === 'codex') {
    return `<ol class="step-list"><li>${esc(t('codexStep1'))}${copyablePre('codex-cmd', `codex mcp add feedmob-intake --url ${mcpUrl}\ncodex mcp login feedmob-intake`)}</li><li>${esc(t('codexStep2'))}</li></ol>`;
  }
  if (accessTab === 'other') {
    const cfg = JSON.stringify({ mcpServers: { 'feedmob-intake': { url: mcpUrl } } }, null, 2);
    return `<p class="muted">${esc(t('otherStep1'))}</p>${copyablePre('other-json', cfg)}`;
  }
  const devicePrompt = lang === 'en'
    ? `Connect to FeedMob Agentic Ads Insights (${mcpUrl}) using RFC 8628 Device Code Flow:\n1. POST ${origin}/oauth/device_authorization (form or JSON, optional client_name) to get an 8-char user_code.\n2. Send me the user_code; I will approve it at ${deviceUrl}.\n3. Poll POST ${origin}/oauth/token with grant_type=urn:ietf:params:oauth:grant-type:device_code & device_code to get your Bearer token. See docs/API.md for the interface contract.`
    : `请通过设备码授权（RFC 8628）接入 FeedMob 智能体广告洞察（MCP：${mcpUrl}）：\n1. 先调用 POST ${origin}/oauth/device_authorization（可传 client_name）取得 8 位验证码并告诉我；\n2. 我到 ${deviceUrl} 输入验证码允许连接；\n3. 你轮询 POST ${origin}/oauth/token（grant_type=urn:ietf:params:oauth:grant-type:device_code）换取访问令牌。接口约定见仓库 docs/API.md。`;
  return `<ol class="step-list">` +
    `<li>${esc(t('deviceStep1'))}</li>` +
    `<li>${esc(t('deviceStep2'))}<div style="margin-top:8px"><small class="muted">${esc(t('deviceUrlLbl'))}</small>${copyablePre('device-url', deviceUrl)}<div style="margin-top:10px"><a class="primary-link" href="/device" target="_blank" rel="noopener noreferrer">${esc(t('openDeviceBtn'))}</a></div></div></li>` +
    `<li>${esc(t('deviceStep3'))}</li>` +
  `</ol>` +
  `<div style="margin-top:18px"><p style="margin-bottom:6px;font-weight:600;font-size:.9rem">${esc(t('devicePromptLbl'))}</p>${copyablePre('device-prompt', devicePrompt)}</div>`;
}

async function accessView() {
  const keys = await api('/keys');
  copyBlocks.clear();
  const origin = location.origin;
  const mcpUrl = `${origin}/mcp`;
  const deviceUrl = `${origin}/device`;

  const typeLabel = k => k.kind === 'oauth' ? t('typeOauth') : k.kind === 'oauth_refresh' ? t('typeOauthRefresh') : t('typeApi');
  const activeCount = keys.filter(k => !k.revoked).length;
  const tabs = [
    ['device', t('tabDevice')],
    ['claude', t('tabClaude')],
    ['codex', t('tabCodex')],
    ['other', t('tabOther')],
  ];

  $('#content').innerHTML = heading(t('accessHead'), t('accessSub'), `<a class="primary-link" href="/device" target="_blank" rel="noopener noreferrer">${esc(t('openDeviceBtn'))}</a>`) +
    `<div class="note">${esc(t('accessNote'))}</div>` +

    `<section class="form-section">` +
      `<p style="margin-bottom:6px;font-weight:600;font-size:.92rem">${esc(t('mcpEndpoint'))}</p>` +
      `${copyablePre('mcp-url', mcpUrl)}` +
      `<div class="tab-bar" role="tablist" style="margin-top:20px">${tabs.map(([id, label]) => `<button type="button" role="tab" aria-selected="${accessTab === id}" class="tab-btn ${accessTab === id ? 'active' : ''}" data-access-tab="${id}">${esc(label)}</button>`).join('')}</div>` +
      `<div id="access-tab-panel" style="margin-top:18px">${renderAccessTab(origin, mcpUrl, deviceUrl)}</div>` +
    `</section>` +

    `<section style="margin-top:28px">` +
      `<div class="section-bar"><div><h2 style="margin-bottom:4px">${esc(t('tokensListTitle'))}</h2><p class="muted" style="margin:0">${esc(t('tokensListSub'))}</p></div><span class="tag approved">${esc(t('tokensSummary', activeCount, keys.length))}</span></div>` +
      `<div class="panel table-wrap" style="margin-top:14px"><table><thead><tr><th>${esc(t('thClient'))}</th><th>${esc(t('thType'))}</th><th>${esc(t('thOwner'))}</th><th>${esc(t('thScope'))}</th><th>${esc(t('thStatus'))}</th><th>${esc(t('thAction'))}</th></tr></thead><tbody>${keys.map(k => `<tr><td>${esc(k.name)}</td><td><span class="tag">${esc(typeLabel(k))}</span></td><td>${esc(k.owner)}</td><td>${esc(k.scope === 'write' ? t('scopeWrite') : t('scopeRead'))}</td><td>${esc(k.revoked ? t('keyRevoked') : t('keyActive'))}</td><td>${!k.revoked ? button('revoke-key', t('revoke'), k.id, 'danger') : ''}</td></tr>`).join('') || `<tr><td colspan="6">${esc(t('emptyKeys'))}</td></tr>`}</tbody></table></div>` +
    `</section>`;
}

async function auditView(id = '') {
  const logs = await api('/audit' + (id ? '?entity_id=' + encodeURIComponent(id) : ''));
  $('#content').innerHTML = heading(t('auditHead'), t('auditSub')) + `<div class="panel table-wrap"><table><thead><tr><th>${esc(t('thWhen'))}</th><th>${esc(t('thActor'))}</th><th>${esc(t('thVerb'))}</th><th>${esc(t('thSnapshot'))}</th></tr></thead><tbody>${logs.map(l => `<tr><td>${date(l.created_at)}</td><td>${esc(l.actor)}</td><td>${esc(l.action)}</td><td><details><summary>${esc(t('viewSnapshot'))}</summary><pre>${esc(JSON.stringify(l.snapshot, null, 2))}</pre></details></td></tr>`).join('') || `<tr><td colspan="4">${esc(t('emptyAudit'))}</td></tr>`}</tbody></table></div>`;
}

async function run(kind, url = null) { const r = await api('/runs', 'POST', { kind, url, idempotency_key: crypto.randomUUID() }); notice(t('taskQueued', r.id)); await load(); }
async function action(name, id) {
  if (name === 'prev') { offset = Math.max(0, offset - 25); return load(); } if (name === 'next') { if (offset + 25 < total) offset += 25; return load(); }
  if (name === 'pilot' || name === 'collect' || name === 'discover' || name === 'briefing') return run({ pilot: 'pilot', collect: 'collection', discover: 'discovery', briefing: 'briefing' }[name]);
  if (name === 'toggle-source-trash') { sourceDeleted = !sourceDeleted; sourceStatus = ''; return load(); }
  if (name === 'toggle-post-trash') { postDeleted = !postDeleted; postStatus = ''; return load(); }
  if (name === 'import') return modal(t('importTitle'), field('url', t('importUrl'), '', 'url'), f => run('import', f.get('url')));
  if (name === 'add-source' || name === 'edit-source') {
    const s = sourceRows.find(x => x.id === id) || {};
    return modal(id ? t('editSourceTitle') : t('addSourceTitle'), field('name', t('srcName'), s.name) + field('url', t('srcUrl'), s.url, 'url') + select('mode', t('srcMode'), ['rss', 'html', 'github', 'manual', 'reddit'], s.mode || 'rss') + area('reason', t('srcReason'), s.reason), async f => {
      const data = Object.fromEntries(f); if (id) data.version = s.version;
      await api('/sources' + (id ? '/' + id : ''), id ? 'PATCH' : 'POST', data); notice(t('srcSaved'));
    });
  }
  if (name === 'add-post' || name === 'edit-post') {
    const p = postRows.find(x => x.id === id) || {};
    const fields = field('slug', t('postSlug'), p.slug || '', 'text', t('postSlugHelp')) + field('title', t('postTitleZh'), p.title || '') + field('title_en', t('postTitleEn'), p.title_en || '') + select('category', t('postCat'), postCategories, p.category || 'briefing') + area('excerpt', t('postExcerptZh'), p.excerpt || '') + area('excerpt_en', t('postExcerptEn'), p.excerpt_en || '') + area('content_md', t('postBodyZh'), p.content_md || '') + area('content_en_md', t('postBodyEn'), p.content_en_md || '') + field('players', t('postPlayers'), (p.players || []).join(', ')) + field('tags', t('postTags'), (p.tags || []).join(', ')) + field('source_item_ids', t('postSources'), (p.source_item_ids || []).join(', ')) + field('author_name', t('postAuthor'), p.author_name || 'FeedMob Research') + field('reading_minutes', t('postMinutes'), p.reading_minutes || 4, 'number') + `<label class="field check"><input type="checkbox" name="featured" ${p.featured ? 'checked' : ''}>${esc(t('postFeatured'))}</label>`;
    return modal(id ? t('editPostTitle') : t('newPostTitle'), fields, async f => {
      const splitList = v => String(v || '').split(',').map(x => x.trim()).filter(Boolean);
      const data = { slug: f.get('slug').trim(), title: f.get('title').trim(), title_en: f.get('title_en').trim(), category: f.get('category'), excerpt: f.get('excerpt').trim(), excerpt_en: f.get('excerpt_en').trim(), content_md: f.get('content_md'), content_en_md: f.get('content_en_md'), players: splitList(f.get('players')), tags: splitList(f.get('tags')), source_item_ids: splitList(f.get('source_item_ids')), author_name: f.get('author_name').trim() || 'FeedMob Research', reading_minutes: Number(f.get('reading_minutes')) || 4, featured: f.get('featured') === 'on' };
      if (id) data.version = p.version;
      await api('/posts' + (id ? '/' + id : ''), id ? 'PATCH' : 'POST', data); notice(id ? t('postUpdated') : t('postCreated'));
    });
  }
  if (name === 'ai-article-item' || name === 'ai-article-batch') {
    const ids = name === 'ai-article-item' ? [id] : [...selectedItems];
    if (!ids.length) return;
    return modal(
      t('aiArticleModalTitle', ids.length),
      field('title', t('aiArticleTitleHint'), '') +
      `<label class="field check"><input type="checkbox" name="auto_publish">${esc(t('aiArticleAutoPub'))}</label>`,
      async f => {
        const title = String(f.get('title') || '').trim() || null;
        const auto_publish = f.get('auto_publish') === 'on';
        const r = await api('/runs', 'POST', { kind: 'article', item_ids: ids, title, auto_publish, idempotency_key: crypto.randomUUID() });
        selectedItems.clear();
        notice(t('aiArticleQueued', r.id));
      }
    );
  }
  if (name === 'draft-item') {
    const created = await api('/posts/draft-from-items', 'POST', { item_ids: [id] });
    notice(t('draftCreated', lang === 'en' ? (created.title_en || created.title) : created.title));
    location.hash = '#posts'; return;
  }
  if (name === 'draft-recent') {
    const cands = await api('/items?status=candidate&limit=5');
    if (!cands.items.length) { notice(t('noCandidatesForDraft'), true); return; }
    const created = await api('/posts/draft-from-items', 'POST', { item_ids: cands.items.map(x => x.id) });
    notice(t('draftBatchCreated', cands.items.length, lang === 'en' ? (created.title_en || created.title) : created.title)); return load();
  }
  if (name === 'edit-item') {
    const i = rows.find(x => x.id === id); return modal(t('editItemTitle'), field('title', t('itemTitle'), i.title) + area('summary_zh', t('itemSumZh'), i.summary_zh) + area('summary_en', t('itemSumEn'), i.summary_en) + area('angle_zh', t('itemAngleZh'), i.angle_zh) + area('angle_en', t('itemAngleEn'), i.angle_en) + select('category', t('postCat'), categories, i.category) + select('status', t('itemStatus'), ['candidate', 'needs_verification', 'dismissed', 'archived'], i.status), async f => { await api('/items/' + id, 'PATCH', { ...Object.fromEntries(f), version: i.version }); notice(t('itemSaved')); });
  }
  if (name === 'retry-item') { const i = rows.find(x => x.id === id); await api('/items/' + id + '/retry', 'POST', { version: i.version }); notice(t('itemRetried')); return load(); }
  const match = name.match(/^(approve|reject|pause|resubmit|delete|restore|publish|unpublish|archive)-(source|item|post)$/);
  if (match) { const [, op, entity] = match; const row = (entity === 'item' ? rows : entity === 'post' ? postRows : sourceRows).find(x => x.id === id); const ep = entity === 'item' ? 'items' : entity === 'post' ? 'posts' : 'sources'; await api('/' + ep + '/' + id + '/' + op, 'POST', { version: row.version }); notice(t('actionSaved')); return load(); }
  if (name === 'item-history' || name === 'post-history') return auditView(id);
  if (name === 'create-key') return modal(t('createKeyTitle'), field('name', t('clientName'), 'Muse') + select('scope', t('thScope'), ['write', 'read'], 'write'), async f => {
    const k = await api('/oauth/pairing-codes', 'POST', Object.fromEntries(f));
    const readyPrompt = buildPairingPrompt(k.code);
    $('#editor').close();
    $('#key-result').innerHTML = `<div class="key-result"><strong>${esc(t('keyOnceBanner'))}</strong><pre style="font-size:1.1rem;font-weight:700;letter-spacing:.06em">${esc(k.code)}</pre><pre>${esc(readyPrompt)}</pre><div class="actions"><button type="button" id="copy-pairing-prompt">${esc(t('copyPromptWithCode'))}</button><button type="button" class="quiet" id="copy-new-key">${esc(t('copyCodeOnly'))}</button><button type="button" class="quiet" id="hide-key">${esc(t('keyHideBtn'))}</button></div></div>`;
    $('#copy-pairing-prompt').onclick = async () => { await navigator.clipboard.writeText(readyPrompt); notice(t('copiedNotice')); };
    $('#copy-new-key').onclick = async () => { await navigator.clipboard.writeText(k.code); notice(t('copiedNotice')); };
    $('#hide-key').onclick = () => $('#key-result').replaceChildren();
    return false;
  });
  if (name === 'revoke-key') { if (!confirm(t('revokeConfirm'))) return; await api('/keys/' + id, 'DELETE'); notice(t('keyRevokedNotice')); return load(); }
  if (name === 'export') {
    let next = 0, data = { schema_version: 1, sources: [], items: [] }; do { const page = await api('/export?offset=' + next); data.sources = page.sources; data.items.push(...page.items); next = page.next_offset; } while (next !== null);
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })), a = document.createElement('a'); a.href = url; a.download = 'advertising-intake.json'; a.click(); URL.revokeObjectURL(url); notice(t('exportedNotice'));
  }
}

document.addEventListener('click', async e => {
  const tab = e.target.closest('[data-access-tab]');
  if (tab) {
    accessTab = tab.dataset.accessTab;
    document.querySelectorAll('[data-access-tab]').forEach(el => {
      const active = el.dataset.accessTab === accessTab;
      el.classList.toggle('active', active);
      el.setAttribute('aria-selected', String(active));
    });
    const panel = $('#access-tab-panel');
    if (panel) panel.innerHTML = renderAccessTab(location.origin, `${location.origin}/mcp`, `${location.origin}/device`);
    return;
  }
  const cp = e.target.closest('[data-copy-id]');
  if (cp) {
    const text = copyBlocks.get(cp.dataset.copyId);
    if (text) {
      try { await navigator.clipboard.writeText(text); notice(t('copiedNotice')); }
      catch { notice(text); }
    }
    return;
  }
  const b = e.target.closest('[data-action]');
  if (!b) return;
  b.disabled = true;
  try { await action(b.dataset.action, b.dataset.id); } catch (err) { notice(err.message, true); } finally { b.disabled = false; }
});
window.addEventListener('hashchange', () => { offset = 0; $('#notice').hidden = true; window.scrollTo(0, 0); load(); });
$('#refresh').onclick = load;
$('#logout').onclick = async () => { try { await api('/logout', 'POST', {}); location.reload(); } catch (e) { notice(e.message, true); } };

function toggleLang() {
  lang = lang === 'zh' ? 'en' : 'zh';
  localStorage.setItem('blog_lang', lang);
  renderChrome();
  if (me) load();
  else renderLoginGate();
}
$('#lang-toggle').onclick = toggleLang;
$('#login-lang-toggle').onclick = toggleLang;

async function login(path, body = {}) {
  const r = await fetch('/auth/' + path, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': loginConfig.csrf }, body: JSON.stringify(body) });
  const data = await r.json(); if (!r.ok) throw Error(data.detail); await bootstrap();
}

function renderLoginGate() {
  renderChrome();
  if (!loginConfig) return;
  $('#dev-login').hidden = !loginConfig.dev_login; $('#dev-login').onclick = () => login('dev').catch(e => $('#login-note').textContent = e.message);
  if (loginConfig.google_client_id) {
    const init = () => {
      google.accounts.id.initialize({ client_id: loginConfig.google_client_id, hd: loginConfig.domain, callback: r => login('google', { credential: r.credential }).catch(e => $('#login-note').textContent = e.message) });
      $('#google-signin').replaceChildren();
      google.accounts.id.renderButton($('#google-signin'), { theme: 'outline', size: 'large', text: 'signin_with', locale: lang === 'en' ? 'en' : 'zh_CN' });
    };
    if (window.google) init(); else { const script = document.createElement('script'); script.src = 'https://accounts.google.com/gsi/client'; script.onload = init; script.onerror = () => $('#login-note').textContent = t('gsiError'); document.head.append(script); }
  } else $('#login-note').textContent = loginConfig.dev_login ? t('devNote') : t('noAuthConfig');
}

async function bootstrap() {
  renderChrome();
  try { me = await api('/me'); $('#identity').textContent = me.email; $('#login').hidden = true; $('#workspace').hidden = false; await load(); }
  catch {
    me = null;
    $('#notice').hidden = true; $('#workspace').hidden = true; $('#login').hidden = false; loginConfig = await (await fetch('/auth/config')).json();
    renderLoginGate();
  }
}
bootstrap();
