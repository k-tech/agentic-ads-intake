# AI-2988 种子信息核验

读取日期：2026-11-23（Asia/Shanghai）。只读官方公开资料，未连接广告账户、未调用付费模型、未发布内容。

父单称第一批17条；按独立主题实际可拆18项（平台5、协议2、玩家5、工具4、地图2）。本次覆盖全部18项，不强凑17。核实表示官方公开资料支持，不能替代生产能力或效果验收；所有条目均待人工审阅。

## 原清单逐项核验

### seed-meta · 不符

原主张：Meta：Ads Manager MCP server（2026-04-29上线，读写，建实体默认paused、人工激活）；Ads Manager内测AI业务助手

日期：2026-04-29（有些为更新日）；类别：平台动态。

官方开发文档确认广告MCP及读写权限；4月29日财报备稿确认当周推出AI connectors公测，且基础AI业务助手已面向受支持界面中的合格广告主全面推出。

差异：原文将基础助手统称内测过时；不能将基础助手普及等同新增代理执行能力全部可用。默认paused细节本轮尚未从官方创建工具文档回查。

证据边界：公告被登录页阻断；精确上线日以财报当周发布为支持，未验证生产账户权限或执行。

来源：[官方来源1](https://developers.facebook.com/documentation/ads-commerce/ads-ai-connectors/ads-mcp-server/ads-mcp-server-get-started)；[官方来源2](https://s21.q4cdn.com/399680738/files/doc_financials/2026/q1/META-Q1-2026-Prepared-Remarks.pdf)。

### seed-google · 核实

原主张：Google：Ask Advisor（beta）、AI Max for Search（自动扩匹配、写标题、挑落地页）

日期：2026-05-20（有些为更新日）；类别：平台动态。

Ask Advisor官方说明为跨Google营销产品的AI代理，英语账户beta。AI Max官方说明包括搜索词匹配、文本定制与最终网址扩展。

差异：AI Max的能力在既定广告活动内优化，不能据此推断为跨平台自主买量代理。AI Max本身已宣布移出beta；Ask Advisor的beta与之不同。

证据边界：文档确认产品与功能说明；未实测账户可用性或效果。

来源：[官方来源1](https://blog.google/products/ads-commerce/ask-advisor/)；[官方来源2](https://blog.google/products/ads-commerce/dsa-upgrade-to-ai-max-2026/)。

### seed-tiktok · 核实

原主张：TikTok：Agentic Hub（2026-06-30）+ TikTok for Business MCP server（约400个工具）

日期：2026-06-30（有些为更新日）；类别：平台动态。

官方6月30日文章介绍Agentic Hub及MCP生态扩展；官方帮助页列完整加载约400工具、渐进加载约40核心工具。

差异：约400是完整目录，不是所有客户端首轮都加载400；6月30日文章不能单独证明MCP首次上线。

证据边界：数量为官方文档描述，未通过获授权tools/list实测。

来源：[官方来源1](https://ads.tiktok.com/business/en/blog/tiktok-agentic-hub-ai-agents-skills-mcp?redirected=1)；[官方来源2](https://ads.tiktok.com/resources/help/article/about-tiktok-for-business-mcp-server?lang=en-GB&redirected=2)。

### seed-openai · 核实

原主张：OpenAI：ChatGPT Ads Manager插件，每次写操作前确认、改后回读

日期：官方未给精确日期（有些为更新日）；类别：平台动态。

官方插件及帮助页确认可管理ChatGPT广告；更改展示具体账户、对象与新旧值后征求批准，成功更新后回读核验。

差异：范围是ChatGPT广告账户，不能写成代管所有平台广告的通用插件。

证据边界：帮助页仅标相对更新时间，未给精确发布日期；未连接广告账户做实测。

来源：[官方来源1](https://openai.com/business/plugins/chatgpt-ads-manager/)；[官方来源2](https://help.openai.com/en/articles/20001558-use-the-chatgpt-ads-manager-plugin)。

### seed-amazon · 核实

原主张：Amazon：Amazon Ads Agent（2026-09更名，预算+产品+素材给过去，AI管其余）

日期：2026-09-29（有些为更新日）；类别：平台动态。

Amazon官方称统一广告平台更名为Amazon Ads Agent，支持sponsored ads、Full-Funnel及Display/Video/Audio；自动模式按目标、产品、素材、预算创建和优化。

差异：并非所有广告主只能全托管；官方保留手动、AI优化和混合模式，部分能力分批推出。

证据边界：核实公告与设计，不等于全部功能已对所有地区账户开放。

来源：[官方来源1](https://advertising.amazon.com/library/news/amazon-ads-agent)。

### seed-adcp · 证据不足

原主张：AdCP：2025-10发布，Yahoo/PubMatic/Magnite等20+家，基于MCP

日期：2025-10-15（有些为更新日）；类别：协议标准。

协议组织自己的2026年3月报告确认2025年10月15日发布并列早期参与者；Magnite官方技术文章确认AdCP在MCP之上，并描述SpringServe卖方测试。

差异：尚未在所读官方原始发布记录核实首发20+企业名单及Magnite当时具体身份；当前会员数不能替代首发人数。

证据边界：发布日期与技术基础已获一手支持；20+及完整名单仍不能整体视作已核实。

来源：[官方来源1](https://adcontextprotocol.org/reports/building-the-future-of-marketing.pdf)；[官方来源2](https://www.magnite.com/blog/why-magnite-built-a-seller-agent-and-what-it-signals-for-adcp/)。

### seed-aamp · 核实

原主张：IAB Tech Lab AAMP 3.0：2026-09，定价/订单/授权的确定性护栏

日期：2026-09-22（有些为更新日）；类别：协议标准。

IAB官方9月22日发布AAMP 3.0，引入OpenProposal串联RFP、提案评估与购买承诺，并继续增强定价、广告包、订单、身份和交易幂等性护栏。

差异：3.0不只是新增护栏；重要增量是OpenProposal，且发布时属于公共征求意见阶段。

证据边界：标准发布不证明跨厂商生产互操作或在用广告订单均受其保护。

来源：[官方来源1](https://iabtechlab.com/press-releases/iab-tech-lab-introduces-aamp-3-0-with-openproposal/)。

### seed-ttd · 核实

原主张：The Trade Desk：Koa Agents

日期：2026-08-21（有些为更新日）；类别：买卖方 Agent。

TTD官方说明Koa对话体验及首批四种专用agent：帮助搜索、活动创建、效果分析、故障排查；媒体计划可生成活动结构，关键决策由人控制。

差异：官方8月页面明确closed beta；不得概括为全部客户已正式商用或无人监管全自动。

证据边界：可用阶段随时间变化；近30天财报记录另列，不据8月页面锁定今日所有账户状态。

来源：[官方来源1](https://www.thetradedesk.com/resources/experience-the-next-generation-of-ai-assistance-with-koa-agents)。

### seed-yahoo · 证据不足

原主张：Yahoo DSP：激活/排障/受众探索三个agent

日期：2026-01-06（有些为更新日）；类别：买卖方 Agent。

官方搜索索引中1月公告列激活、排障、受众探索及Yours/Mine/Ours框架；7月Blueprint IQ官方索引列两个原生agent，并把受众助手列为后续。

差异：三个工作流不能等同三个均已上线的原生agent。官方正文直取遇999，帮助页渲染正文不足。

证据边界：本条未取得完整官方公告正文；索引摘要仅作定位线索，不能将完整复合主张认证通过。

来源：[官方来源1](https://www.yahooinc.com/press/yahoo-dsp-advances-its-buying-platform-with-new-agentic-ai-capabilities)；[官方来源2](https://www.yahooinc.com/blog/introducing-blueprint-iq-native-ai-agents-in-yahoo-dsp)；[官方来源3](https://help.yahooinc.com/dsp-api/docs/yahoo-dsp-and-agentic-ai)。

### seed-pubmatic · 不符

原主张：PubMatic：AgentOS

日期：2026-01-05（有些为更新日）；类别：买卖方 Agent。

PubMatic官方宣布AgenticOS，允许广告主设目标、边界和素材要求，组合agent执行规划、交易、监控与优化；官方称已用于CTV和视频。

差异：正确名称AgenticOS，非AgentOS。

证据边界：厂商实盘案例及性能数字属于其自述，未独立取得投放日志验证。

来源：[官方来源1](https://pubmatic.com/news/pubmatic-launches-agenticos-the-operating-system-for-agent-to-agent-advertising/)；[官方来源2](https://pubmatic.com/solutions/agents/)。

### seed-viant · 核实

原主张：Viant：Lattice Brain

日期：2026-01-05（有些为更新日）；类别：买卖方 Agent。

Viant官方发布Outcomes，称由AI Lattice Brain决策架构驱动，将Household ID、IRIS_ID、供给质量与投放信号用于自主优化。

差异：Lattice Brain是Outcomes背后的决策架构名称，不是独立可连接的通用MCP工具名称。

证据边界：核实产品发布与厂商所述设计；未独立验证自主程度或CPA/ROAS效果。

来源：[官方来源1](https://investors.viantinc.com/news-releases/news-release-details/viant-launches-outcomes-first-fully-autonomous-open-internet-ad/)。

### seed-magnite · 核实

原主张：Magnite：SpringServe卖方agent

日期：2026-01-06（有些为更新日）；类别：买卖方 Agent。

Magnite官方说明将卖方agent嵌入SpringServe，并于2025年12月与Scope3测试；10月14日官方另述LG Home Screen经Seller Agent开放agentic buying及首个H/L Toyota案例。

差异：应区分SpringServe卖方agent、ClearLine及后续Orchestration路线；不可将所有Magnite agentic案例都写成SpringServe部署。

证据边界：10月14日案例早于近30天窗口，不作为本轮新增近30天新闻；未取得真实订单或投放数据。

来源：[官方来源1](https://www.magnite.com/blog/why-magnite-built-a-seller-agent-and-what-it-signals-for-adcp/)；[官方来源2](https://www.magnite.com/press/lg-ad-solutions-and-magnite-expand-partnership-to-advance-agentic-buying-on-the-home-screen/)。

### seed-supermetrics · 核实

原主张：Supermetrics MCP：150+数据源

日期：官方未给精确日期（有些为更新日）；类别：MCP 工具。

官方MCP公开目录本次列176个数据源，含广告、分析、CRM等；官方说明可通过一个MCP连接访问账户已有数据源。

差异：150+的下界仍成立；176不是176个广告平台，也不等于每个源具有同样读写能力。

证据边界：订阅/API权限、连接账户和各源功能决定实际可用性；目录数会变化。

来源：[官方来源1](https://docs.supermetrics.com/docs/supermetrics-mcp-server)；[官方来源2](https://mcp.supermetrics.com/datasources)。

### seed-adsmaa · 不符

原主张：AdsMAA：Meta 180个MCP工具

日期：2026-03-31（有些为更新日）；类别：MCP 工具。

AdsMAA官方MCP Tools Reference明确标65个工具，列Meta集成、活动和分析等操作。

差异：所读官方参考是65，不是180。日期为页面更新日期，非首次发布日；没有找到180的官方版本依据。

证据边界：文档数量不等于已验证实际服务tools/list；不据此断言历史从未有180。

来源：[官方来源1](https://adsmaa.com/docs/mcp-server/mcp-tools-reference)；[官方来源2](https://adsmaa.com/docs)。

### seed-synter · 核实

原主张：Synter Media：接43个广告平台

日期：官方未给精确日期（有些为更新日）；类别：MCP 工具。

Synter官方文档写43个平台，支持MCP与REST接入，明确不同平台的报表、创意、写操作依平台API及账户权限变化。

差异：43是厂商目录覆盖数，不等于43个平台全部功能一致或本账户均连通；旧域名/旧索引有27等历史口径。

证据边界：本轮未注册、付费或连接广告账户；数字为当前官方目录陈述。

来源：[官方来源1](https://docs.synterai.com/mcp/overview)；[官方来源2](https://synter.dev/)。

### seed-x · 不符

原主张：X Ads MCP：23个工具

日期：官方未给精确日期（有些为更新日）；类别：MCP 工具。

X官方当前文档说明远程Ads MCP及74个工具，覆盖分析、目标受众、创意、转化与活动管理；广告活动和line item创建为paused。

差异：23已不是本次读取的当前官方数量，当前为74；不能用第三方旧文章冻结今日目录。

证据边界：未调用受鉴权的tools/list；发布日期未明，无法仅据现页确定从23扩至74的日期。

来源：[官方来源1](https://docs.x.com/x-ads-api/mcp)。

### seed-soku · 核实

原主张：市场地图参考：https://soku.ai/blog/agentic-advertising

日期：2026-10-19（有些为更新日）；类别：市场地图。

已读Soku自己发布的agentic advertising文章，覆盖执行循环、平台入口及护栏，页面存在且主题相关。

差异：这是广告agent厂商的编辑/营销内容，非中立标准组织；不能用它代替各平台一手文档或独立验证其全部供应商主张。

证据边界：本条只核实来源存在与内容范围，不为全文所有断言背书。

来源：[官方来源1](https://soku.ai/blog/agentic-advertising)。

### seed-alkimi · 核实

原主张：市场地图参考：https://www.alkimi.org/news/agentic-advertising-market-map-2026

日期：2026-10-27（有些为更新日）；类别：市场地图。

Alkimi自己的市场地图文章可读，按标准、市场/测试平台、买方、卖方、大平台等六组归类，声明非排名。

差异：它是厂商整理，不是对各玩家生产能力的审计；包含二手报道链接，需逐项回查。

证据边界：文章日期在近30天内，但作为父单已有种子不重复算新增动态。

来源：[官方来源1](https://www.alkimi.org/news/agentic-advertising-market-map-2026)。

## 最近30天补充动态

窗口：2026-10-25至2026-11-23，目的性检索，不声称全网覆盖。Alkimi 10月27日地图已在种子中，不重复计算新增。

### 2026-11-16 · new-adcp-33rc · 核实

原主张：新增候选：AdCP 3.3.0-rc.0于2026-11-16发布

官方仓库版本记录写3.3.0-rc.0为首个release candidate；不应将RC写作GA。

类别：协议标准；差异：是协议预发布节点；具体SDK支持须针对同一bundle另查。

证据边界：已用匿名HTTP读到raw正文；main分支可变，未固定提交SHA。

来源：[官方来源1](https://github.com/adcontextprotocol/adcp/blob/main/docs/reference/release-notes.mdx)；[官方来源2](https://raw.githubusercontent.com/adcontextprotocol/adcp/main/docs/reference/release-notes.mdx)。

### 2026-11-20 · new-iab-summit · 核实

原主张：新增候选：IAB Tech Lab发布11月5日Agentic Summit实践回顾

IAB官方回顾介绍OpenProposal演示、卖方可视化工作流及ARTF/Deals API测试，强调共享交易语义与人工责任。

类别：协议标准；差异：发布日来自RSS，活动实际发生日为2026-11-05；演示与个别测试不能推导全行业生产成熟。

证据边界：文章里的性能数字是演讲者自述，本条不把它们作为独立效果事实。

来源：[官方来源1](https://iabtechlab.com/agentic-advertising-in-practice-at-our-international-summit/)；[官方来源2](https://iabtechlab.com/feed/)。

### 2026-11-11 · new-iabaustralia-pilot · 核实

原主张：新增候选：IAB Australia披露agentic试点仍在合成数据沙盒

IAB Australia公布12家组织参与、34份报告及0真实媒体花费，描述OpenProposal跨夏令时周数和审批/booking问题的沙盒验证。

类别：协议标准；差异：这是该澳洲试点的阶段，不代表全部agentic广告市场均无实盘。

证据边界：数字为项目组织者报告；本轮未复跑其实验或验证34份工单。

来源：[官方来源1](https://www.iabaustralia.com.au/guideline/what-australia-is-learning-about-agentic-advertising/)。

### 2026-11-09 · new-pubmatic-q3 · 核实

原主张：新增候选：PubMatic Q3披露120+ agentic campaigns及14,000+ AI-powered deals

PubMatic官方业绩稿披露120+ agentic campaigns、14,000+ AI-powered deals，并说明Campaign Insights Agent每日检查节奏、投放、定向与效果问题。

类别：买卖方 Agent；差异：核实的是公司公开披露，并非独立审计这些运营数字；AI-powered deal不自动等于完全自主订单。

证据边界：没有生产日志、客户逐笔订单或独立归因研究；不把宣称的效率/效果改善作为已验证因果结果。

来源：[官方来源1](https://pubmaticinc.gcs-web.com/news-releases/news-release-details/pubmatic-announces-record-third-quarter-2026-financial-results)。

### 2026-11-09 · new-ttd-q3 · 核实

原主张：新增候选：TTD Q3披露Koa媒体计划建活动及MCP受众协作测试

TTD官方备稿描述早期测试把客户媒体计划转成活动结构、预算和flight，且通过MCP与数据伙伴交换受众目标；同时说明仍在beta。

类别：买卖方 Agent；差异：财报披露早期测试，不能写成全面GA或已证明所有客户效果。

证据边界：第一次已读官方PDF的相关段落，后续find超时；未取得客户账户运行记录。

来源：[官方来源1](https://s205.q4cdn.com/467402606/files/doc_earnings/2026/q3/transcript/The-Trade-Desk-Third-Quarter-2026-Conference-Call-Prepared-Remarks.pdf)。

### 2026-11-04 · new-ttd-dstillery · 核实

原主张：新增候选：Ask Koa与Dstillery DS-1连接中途受众工作流

TTD官方媒体页及Dstillery官方press索引确认双方公布DS-1/Koa在活动运行中构建定制受众的方向。

类别：买卖方 Agent；差异：TTD页标Adweek，属于官方转载媒体摘要；只能核实双方公开该合作，不能把几分钟对比几天当独立性能实验。

证据边界：没有GA资格、客户实盘或SDK调用证据；可用范围与延迟未验证。

来源：[官方来源1](https://www.thetradedesk.com/press-room/the-trade-desk-and-dstillery-link-ai-agents-to-build-custom-audiences-mid-campaign)；[官方来源2](https://dstillery.com/press/?sortby=title)。

## 覆盖与缺口

- Meta默认paused创建细则未回查官方工具参考；基础助手与新增代理执行能力须区分。
- AdCP首发20+企业名单、Magnite首发身份尚未从官方原始发布记录核实。
- Yahoo直取公告999，帮助页正文渲染不足；三工作流不等同三原生agent。
- 工具数和目录会变化，本次未使用用户凭据或受鉴权tools/list核验。
- 无供应商生产账户、逐笔订单、投放日志及独立效果验证；没有把公告当成运行验收。
- 近30天动态为针对重点来源的目的性检索，非全网全量清单。
- raw GitHub main分支未锁定commit，后续可能变化。

结构化结果见同目录 verification.json。无任何条目自动获准发布。
