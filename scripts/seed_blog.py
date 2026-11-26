"""Idempotent seed for initial grounded editorial blog posts linked to verified candidate items."""
from datetime import datetime, timezone
from sqlalchemy import select
from app.models import Session, Item, BlogPost, Audit

POSTS = [
    {
        "slug": "agentic-advertising-2026-landscape",
        "title": "2026 智能体广告全景：谁已落地生产环境，谁仍在协议与试水期？",
        "title_en": "Agentic Advertising in 2026: Who Has Shipped Production Agents, and What Remains Experimental",
        "excerpt": "基于 23 条经原文核验的一手动态，拆解平台原生 MCP、买卖方 DSP Agent、AdCP / IAB AAMP 协议标准与跨平台工具链的真实落地成熟度。",
        "excerpt_en": "Synthesizing 23 source-grounded signals across platform MCP servers, DSP buying agents, AdCP / IAB AAMP standards, and cross-platform ad tooling.",
        "category": "briefing",
        "featured": True,
        "reading_minutes": 7,
        "author_name": "FeedMob Research",
        "published_at": datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc),
        "players": ["Meta", "TikTok", "Google", "Amazon", "The Trade Desk", "Yahoo DSP", "AdCP", "IAB Tech Lab", "Supermetrics", "Synter"],
        "tags": ["Agentic Advertising", "CTV", "Performance Ads", "MCP", "AdCP", "AAMP 3.0"],
        "source_urls": [
            "https://www.alkimi.org/news/agentic-advertising-market-map-2026",
            "https://soku.ai/blog/agentic-advertising",
            "https://business.meta.com/news/advertising-week-new-york-2026/",
            "https://ads.tiktok.com/business/en/blog/tiktok-agentic-hub-ai-agents-skills-mcp?redirected=1",
            "https://www.thetradedesk.com/press-room/the-trade-desk-and-dstillery-link-ai-agents-to-build-custom-audiences-mid-campaign",
            "https://www.yahooinc.com/press/yahoo-dsp-advances-its-buying-platform-with-new-agentic-ai-capabilities",
            "https://advertising.amazon.com/library/news/amazon-ads-agent",
            "https://raw.githubusercontent.com/adcontextprotocol/adcp/main/docs/reference/release-notes.mdx",
            "https://iabtechlab.com/agentic-advertising-in-practice-at-our-international-summit/",
        ],
        "content_md": """## 一、为什么 2026 年是智能体广告的「结构分水岭」

过去一年，广告行业的 AI 讨论正在从「用大模型生成文案和素材」转向「让智能体直接参与媒介规划、受众构建、跨平台报表与程序化交易」。从目前已核验的一手发布来看，整个生态已分化出清晰的四层结构：

1. **平台原生执行层与 MCP 入口**：Meta、TikTok、Google 等大型媒体平台正在把广告账户读取、素材上传、预览分析乃至草稿创建封装成 MCP Server 或代理技能（Agent Skills）。
2. **程序化买方与 CTV 协作层**：The Trade Desk、Yahoo DSP、Amazon Ads 正在把 Agent 能力直接嵌入 DSP 内部，缩短受众搭建与跨漏斗投放链路。
3. **开放协议与治理标准层**：AdCP 3.3（发布候选）与 IAB Tech Lab AAMP 3.0 正在解决「跨组织代理互操作、线下/CTV 媒体统一购买与审计护栏」问题。
4. **跨平台 MCP 聚合中间件**：Supermetrics、Synter 等工具通过托管 MCP 将多平台广告报表与执行能力统一暴露给 Codex、Claude 等客户端。

## 二、核心玩家到底做到了什么程度？

根据目前持续监测到的官方公告、版本记录与峰会实践，不同玩家之间存在显著的「落地成熟度差」——这也是做投放与产品规划时最需要区分的事实边界：

| 玩家 / 协议 | 核心动作 | 当前阶段 | 关键事实与边界 |
|---|---|---|---|
| **Meta** | Ads MCP 扩展工作流、Muse for Small Business | `available` | 支持在外部 AI 工具上传素材、预览 FB/IG 广告与看趋势，但代理输出以草稿形式进入 Ads Manager，需广告主权限与明确批准才可上线。 |
| **TikTok** | TikTok for Business MCP & Agentic Hub | `available` | 已接入 Claude、Kimi、Manus、Perplexity、Replit、Snowflake、腾讯 WorkBuddy 及 IAB Agent Registry，使用量较推出时增长逾 200%。 |
| **Yahoo DSP** | MCP 激活 + 常驻诊断代理 | `available` | 现已支持经 MCP 连接外部代理激活与受众发现；优化、QA 和高级测量代理计划于 2026 年陆续推出。 |
| **The Trade Desk** | Ask Koa × Dstillery DS-1；Netflix Kokai 合作 | `available` / `announced` | Ask Koa 与 Dstillery 打通实现投放中分钟级定制受众构建；Netflix Kokai 开放逾 400 万细分受众，但 DSP 衡量能力仍在推出中。 |
| **Amazon Ads** | 统一更名为 Amazon Ads Agent | `announced` | 整合赞助广告与全漏斗/展示/视频/音频活动，支持人工、AI 或混合投放模式；DVA+ 计划自 10 月下旬开始上线。 |
| **Google Ads / DV360** | Data Manager API 代理技能；DV360 API v5 | `available` / `beta` | Data Manager API 已提供通话转化与代理编码技能；DV360 API v5 响应式 YouTube 广告管理仍处公开测试版。 |
| **AdCP** | 3.3.0-rc.0（2026-11-16） | `release_candidate` | 将线性电视、排期、线下媒体与程序化买方路径统一，加入 `sync_creatives` 与授权门槛，仍属 RC 发布候选。 |
| **IAB Tech Lab** | AAMP 3.0 / OpenProposal / SCO / ECAPI | 峰会实测 / 指南发布 | 伦敦峰会展示实时交易测试（披露交易可见性提升 25 倍、某案例 CPM 下降 26%），强调人类监督与跨公司可信执行仍待完善。 |

## 三、所有头部方案的共同底线：人机共创 + 预算与审批护栏

把这些已经上线或测试中的案例放在一起看，一个非常明确的工程共识正在形成：**行业并没有走向「全自动无监督花钱」，而是走向「代理起草与诊断 + 人工审批与熔断」**。

- **Meta Ads MCP** 明确将代理产出落为 Ads Manager 草稿，由广告主权限和显式批准把关上线；
- **Supermetrics MCP** 默认将新建广告活动设为暂停（paused），等待人工审核后再激活；
- **IAB Tech Lab** 在峰会总结中将「人类监督、治理边界与责任分工」列为跨公司代理协作的核心前提；
- **AdCP 3.3** 把「人工门控（human-gated）」作为与程序化购买并列的一等路径写入协议规范。

## 四、对 FeedMob 与效果 / CTV 团队的启示

1. **先把「可审计的证据链」立住**：在代理参与投放分析与提案时，每条结论和建议都应可追溯到一手数据、API 诊断或原文规范，而不是黑盒生成。
2. **关注 CTV 与多渠道测量衔接**：无论是 AdCP 3.3 统一线性电视与程序化购买、TTD 与 Netflix/OptimizeRx 的跨渠道测量探索，还是 Amazon Ads Agent 的全漏斗整合，CTV 与效果广告的边界都在加速打通。
3. **用 MCP 把内部运营工作流串起来**：对内通过 MCP 连接投放数据、诊断规则与选题研究，对外保留严谨的人工复核闸门，才能既提效又守住预算与合规底线。""",
        "content_en_md": """## 1. Why 2026 Marks a Structural Shift in Agentic Advertising

Over the past year, AI in advertising has moved beyond copy and creative generation into **agentic media planning, mid-flight audience building, cross-platform reporting via MCP, and protocol-level buying**. Based on 23 source-grounded industry signals tracked in this observatory, the market has crystallized into four layers:

1. **Platform-Native MCP & Agent Skills**: Meta, TikTok, and Google are exposing account analytics, creative upload, previews, and diagnostic skills directly to external AI tools.
2. **Programmatic & CTV Buying Agents**: The Trade Desk, Yahoo DSP, and Amazon Ads are embedding agentic workflows directly into DSP execution.
3. **Open Protocols & Governance**: AdCP 3.3 (release candidate) and IAB Tech Lab's AAMP 3.0 are establishing shared schemas, human-gated approvals, and cross-org transaction rules.
4. **Cross-Platform MCP Middleware**: Supermetrics and Synter provide hosted MCP layers connecting dozens of ad networks to coding and reasoning agents.

## 2. Where Major Players Actually Stand

Separating **generally available (`available`)** capabilities from **beta / RC / announced** roadmaps is essential for media and engineering teams:

| Player / Spec | Core Move | Maturity | Verified Reality & Guardrails |
|---|---|---|---|
| **Meta** | Ads MCP workflow expansion & Muse SMB | `available` | Uploads creatives and previews FB/IG ads inside external AI tools; agent-staged work lands as drafts in Ads Manager requiring advertiser approval. |
| **TikTok** | TikTok for Business MCP & Agentic Hub | `available` | Connected across Claude, Kimi, Manus, Perplexity, Replit, Snowflake, Tencent WorkBuddy, and IAB Agent Registry (>200% advertiser adoption growth). |
| **Yahoo DSP** | MCP activation + resident diagnostic agent | `available` | Supports external agents via MCP for activation & audience discovery; optimization, QA, and advanced measurement agents roll out across 2026. |
| **The Trade Desk** | Ask Koa × Dstillery DS-1; Netflix Kokai | `available` / `announced` | Links Ask Koa with DS-1 to build custom audiences mid-campaign in minutes; Netflix Kokai opens 4M+ segments with DSP measurement upcoming. |
| **Amazon Ads** | Rebranded unified Amazon Ads Agent | `announced` | Unifies sponsored, full-funnel, display/video/audio campaigns with manual, AI, or hybrid modes; DVA+ rollout starts late October. |
| **Google Ads / DV360** | Data Manager API skills; DV360 API v5 | `available` / `beta` | Data Manager API adds call conversions, row-level diagnostics, and agent coding skills; DV360 API v5 responsive YouTube ad management is public beta. |
| **AdCP** | Release `3.3.0-rc.0` (2026-11-16) | `release_candidate` | Unifies scheduled, human-gated, and offline/linear media with programmatic buying; SDK-backed status requires exact bundle integration evidence. |
| **IAB Tech Lab** | AAMP 3.0 / OpenProposal / SCO / ECAPI | Summit Pilots | London Summit live tests showed OpenProposal + ARTF + Deals API (citing 25x deal visibility and 26% CPM drop in a test case), highlighting governance needs. |

## 3. The Shared Guardrail: Human Approval & Draft-First Execution

Across production deployments, the industry is converging on **supervised agency** rather than unsupervised spend:

- **Meta Ads MCP** stages agent work as drafts inside Ads Manager pending explicit human launch approval.
- **Supermetrics MCP** defaults newly created campaigns to paused for human review.
- **IAB Tech Lab** emphasized human oversight, data boundaries, and accountability as prerequisites for cross-company trusted execution.
- **AdCP 3.3** encodes human-gated buying paths directly alongside programmatic execution.

## 4. Takeaways for FeedMob & Performance / CTV Teams

1. **Auditability first**: Keep every briefing, optimization recommendation, and campaign change anchored to primary evidence and versioned approvals.
2. **Watch CTV + measurement convergence**: AdCP 3.3's offline/linear unification and TTD's Netflix/OptimizeRx partnerships signal tighter CTV-to-performance attribution.
3. **Adopt MCP where governance is clear**: Use MCP for cross-platform reporting, diagnostics, and draft preparation while keeping budget and go-live approvals firmly human-gated.""",
    },
    {
        "slug": "adcp-and-iab-aamp-protocol-convergence",
        "title": "协议层加速收敛：AdCP 3.3 候选版与 IAB Tech Lab AAMP 3.0 实战解析",
        "title_en": "Protocol Convergence: Inside AdCP 3.3.0-rc.0 and IAB Tech Lab AAMP 3.0",
        "excerpt": "AdCP 3.3.0-rc.0 将排期、人工门控与线性电视等线下媒体纳入统一购买路径；IAB Tech Lab 则在伦敦峰会展示了 AAMP 3.0 与 OpenProposal 的实时交易测试。",
        "excerpt_en": "How AdCP 3.3.0-rc.0 unifies linear/offline media with programmatic buying, and what IAB Tech Lab demonstrated with AAMP 3.0 and OpenProposal.",
        "category": "protocol",
        "featured": False,
        "reading_minutes": 5,
        "author_name": "FeedMob Research",
        "published_at": datetime(2026, 11, 22, 10, 0, tzinfo=timezone.utc),
        "players": ["AdCP", "@adcp/sdk", "Python `adcp`", "IAB Tech Lab", "The Trade Desk", "WPP Media", "Databricks"],
        "tags": ["AdCP", "AAMP 3.0", "OpenProposal", "Supply Chain Object", "ECAPI", "CTV"],
        "source_urls": [
            "https://raw.githubusercontent.com/adcontextprotocol/adcp/main/docs/reference/release-notes.mdx",
            "https://iabtechlab.com/agentic-advertising-in-practice-at-our-international-summit/",
            "https://iabtechlab.com/updating-the-supply-chain-object-finally/",
            "https://iabtechlab.com/guidelines-for-providing-ecapi-events-to-data-clean-rooms-ready-for-implementers/",
        ],
        "content_md": """## 协议层的核心命题：让不同公司的 Agent 能安全谈生意

当买方 DSP、卖方 SSP、测量方与数据洁净室各自引入 AI 智能体后，单靠私有 API 很难实现跨组织协同。2026 年 11 月以来，**AdCP（Ad Context Protocol）** 与 **IAB Tech Lab** 的标准推进提供了两条值得持续跟踪的协议主线。

## 一、AdCP 3.3.0-rc.0：把线下与人工门控写进同一套协议

根据 2026-11-16 发布的 `3.3.0-rc.0` 版本说明，AdCP 3.3 的重点在于**打破程序化购买与传统排期/线下媒介之间的协议割裂**：

- **统一购买路径**：将定期排期、人工门控（human-gated）与线性电视、印刷、户外数字屏（DOOH）纳入与程序化广告一致的购买、提案、账户、创意与交付报告流程。
- **治理与发现增强**：`rc.0` 新增预发布固定项（pins）、非固定发现、匿名能力声明、无需推送成员列表的受众定向，以及已声明的 `sync_creatives` 分配操作与社交分发标识类型。
- **SDK 实证门槛**：文档同时给出了严格的工程标尺——`@adcp/sdk` 17.0.0-beta.29 与 Python `adcp` 10.0.0b20 已支持该 RC bundle，但**只有精确 bundle 的 SDK 支持与集成证据发布后，检查点才算 SDK-backed**，目前 `3.3.0-rc.0` 仍属发布候选而非稳定商用版。

## 二、IAB Tech Lab 伦敦峰会：AAMP 3.0 与实时交易测试

在 IAB Tech Lab 国际峰会上，来自 WPP Media、The Trade Desk、Databricks、FOX、Horizon Media 等十余家机构共同展示了代理式广告的实战链路：

- **OpenProposal 与 Deals API**：AAMP 3.0 的 OpenProposal 用于买卖双方代理的提案协作，配合卖家代理、ARTF 容器与 Deals API 跑通了实时交易测试。
- **可量化信号与治理短板**：峰会案例披露了交易可见性提升 25 倍、某广告活动 CPM 下降 26% 的测试结果；但与会方同时强调，**人工审批、治理护栏、数据边界与跨公司可信执行机制**仍是大规模商业化前的关键待完善项。
- **配套底层标准更新**：IAB Tech Lab 同期推进了 Supply Chain Object（供应链对象）更新，并发布了面向实施者的 ECAPI 事件接入数据洁净室指南，补齐供应链透明度与隐私计算接口。

## 三、FeedMob 的观察视角

对于关注 CTV 与多渠道效果归因的团队而言，协议层的意义不在于概念炒作，而在于两个具体变化：**提案/排期开始结构化（OpenProposal / AdCP）**，以及**人工审批门控正在成为协议内建原语**。后续我们将继续追踪 AdCP 3.3 正式版落地情况及 AAMP 3.0 的具体实现文档。""",
        "content_en_md": """## Why Protocols Matter Now

Once buy-side DSPs, sell-side SSPs, publishers, and clean rooms each run their own AI agents, proprietary APIs create fragmentation. Recent releases from **AdCP (Ad Context Protocol)** and **IAB Tech Lab** show how open standards are converging around structured proposals, cross-media buying, and human governance.

## 1. AdCP 3.3.0-rc.0: Unifying Offline, Linear TV, and Programmatic Paths

Published on November 16, 2026 as a release candidate (`3.3.0-rc.0`), AdCP 3.3 focuses on bringing scheduled, human-gated, and offline/linear media (linear TV, print, DOOH) onto the same buying, proposal, account, creative, and delivery-reporting workflow as programmatic ads.

- Key additions in `rc.0` include pre-release pins, unpinned discovery, anonymous capabilities, declared `sync_creatives` assignment operations, audience targeting without member pushes, and governance/compliance gates.
- Notably, the release notes enforce a strict verification bar: `@adcp/sdk` `17.0.0-beta.29` and Python `adcp` `10.0.0b20` support the RC bundle, yet checkpoints are only considered SDK-backed once exact bundle support and integration evidence are published.

## 2. IAB Tech Lab Summit: AAMP 3.0, OpenProposal & Deals API

At IAB Tech Lab's London International Summit, participants including WPP Media, The Trade Desk, Databricks, FOX, and Horizon Media demonstrated live agentic transactions combining AAMP 3.0's `OpenProposal`, seller agents, ARTF containers, and the Deals API (citing 25x deal visibility improvement and a 26% CPM reduction in a case example).

Crucially, speakers underscored that **human oversight, data boundaries, accountability, and cross-company trusted execution** remain open engineering work. Alongside AAMP, Tech Lab also updated the **Supply Chain Object** specification and published implementer guidelines for **ECAPI events in Data Clean Rooms**.

## 3. Editorial Takeaway

Watch two concrete shifts rather than hype: **proposals and IO-style workflows are becoming machine-readable**, and **human approval gates are being codified directly into the protocol layer**.""",
    },
    {
        "slug": "mcp-ad-tooling-meta-tiktok-synter-supermetrics",
        "title": "广告 MCP 工具链成型：Meta、TikTok 与第三方连接器如何重塑投放工作流",
        "title_en": "Ad Tech Meets MCP: Meta Ads MCP, TikTok Agentic Hub, Supermetrics & Synter",
        "excerpt": "官方平台正在把广告后台直接接入 Claude、Codex 等 AI 客户端，而第三方托管 MCP 则主打跨 40+ 广告平台的统一报表读取与诊断。",
        "excerpt_en": "Comparing first-party ad MCP servers from Meta and TikTok with multi-platform MCP connectors like Supermetrics and Synter.",
        "category": "mcp_tools",
        "featured": False,
        "reading_minutes": 5,
        "author_name": "FeedMob Research",
        "published_at": datetime(2026, 11, 21, 10, 0, tzinfo=timezone.utc),
        "players": ["Meta", "TikTok", "Synter", "Supermetrics", "Claude", "Codex", "Snowflake", "Databricks", "Kochava"],
        "tags": ["MCP", "Meta Ads MCP", "TikTok Agentic Hub", "Supermetrics", "Synter", "Workflow"],
        "source_urls": [
            "https://business.meta.com/news/advertising-week-new-york-2026/",
            "https://ads.tiktok.com/business/en/blog/tiktok-agentic-hub-ai-agents-skills-mcp?redirected=1",
            "https://docs.synterai.com/mcp/overview",
            "https://docs.supermetrics.com/docs/supermetrics-mcp-server",
        ],
        "content_md": """## MCP 正在成为广告工作流的「通用插座」

在所有已经进入生产可用（`available`）状态的智能体广告能力中，**MCP（Model Context Protocol）工具链**是目前落地最直观、广告主与代理商最容易立刻上手的方向。当前已形成「平台官方 MCP」与「跨平台聚合 MCP」两条路径。

## 一、平台官方 MCP：把原生能力嵌进客户日常用的 AI 工具

- **Meta Ads MCP 工作流扩展**：Meta 在 2026 年纽约广告周披露，大客户与代理商已可在自己使用的 AI 工具中直接上传素材、预览 Facebook 与 Instagram 广告、查看趋势并下钻分析；目前已有 10 家生态伙伴（包括 AdManage.ai、Databricks、Kochava、Perplexity、Snowflake、Triple Whale 等）将 MCP 接入产品。关键设计在于：**代理暂存的所有修改都会作为草稿进入 Ads Manager，由广告主权限和明确批准把关上线**。
- **TikTok for Business MCP 与 Agentic Hub**：TikTok 宣布其 MCP 已作为连接器接入 Claude、Kimi、Manus、Perplexity、Replit、Snowflake、腾讯 WorkBuddy 及 IAB Tech Lab Agent Registry，覆盖广告创建、创意管理、成效报告、受众洞察与商品目录技能；自推出以来，使用该 MCP 的广告主数量增长逾 200%。

## 二、跨平台 MCP 中间件：一个端点接入多渠道报表与排查

- **Synter 托管 MCP 与 REST API**：面向 Codex 等客户端提供单个托管 MCP 端点，可接入 43 个广告平台的报表读取与投放管理，覆盖 Google Ads、Meta Ads、预算节奏检查、转化审计与 GAQL 诊断，账户读写严格依赖 OAuth 授权。
- **Supermetrics MCP Server**：作为独立产品将 AI 应用与 n8n 等工作流直连 Supermetrics 营销数据源（需有效订阅与 API 权限），并采用「新建活动默认暂停」的安全机制，便于团队审核后再启用。

## 三、实践建议：为什么「草稿化 + 权限隔离」不可或缺

对比这四套工具可以发现，真正能在真实投放中跑起来的 MCP 服务，都不追求「一句话直接花钱」，而是把价值放在 **跨工具数据调取、诊断排查、批量素材/广告草稿生成** 上，同时用 OAuth 权限与草稿确认守住风险边界。""",
        "content_en_md": """## MCP as the Universal Plug for Ad Operations

Among all `available` agentic advertising capabilities tracked so far, **Model Context Protocol (MCP) servers** represent the fastest path to real daily utility for media buyers and growth engineers. Two complementary models have emerged: first-party platform MCP servers and cross-platform MCP aggregators.

## 1. First-Party Platform MCP Servers

- **Meta Ads MCP Expansion**: Announced at Advertising Week New York 2026, Meta's Ads MCP lets enterprise advertisers and agencies upload creatives, preview Facebook and Instagram ads, inspect trends, and drill down on performance from within their preferred AI tools—with 10 partners (including Databricks, Kochava, Perplexity, Snowflake, and Triple Whale) integrating it. Critically, agent-staged edits land as **drafts in Ads Manager**, requiring advertiser permissions and explicit approval before going live.
- **TikTok for Business MCP & Agentic Hub**: TikTok's MCP now ships as a connector across Claude, Kimi, Manus, Perplexity, Replit, Snowflake, Tencent WorkBuddy, and the IAB Tech Lab Agent Registry, exposing campaign, creative, reporting, audience, and catalog skills—driving over 200% growth in adopting advertisers since launch.

## 2. Cross-Platform MCP Middleware

- **Synter**: Provides a hosted MCP endpoint and REST API connecting clients such as Codex to 43 ad platforms (including Google Ads and Meta Ads) for reporting, pacing checks, conversion audits, and GAQL diagnostics behind OAuth scopes.
- **Supermetrics MCP Server**: Connects AI apps and workflow engines such as n8n directly to Supermetrics marketing data sources, defaulting newly created campaigns to a paused state pending human review.

## 3. Practical Pattern: Draft-First + Scoped OAuth

The winning operational pattern is clear: use MCP to eliminate manual dashboard switching during diagnostics, reporting, and campaign drafting, while enforcing scoped OAuth and human sign-off before spend goes live.""",
    },
    {
        "slug": "ctv-and-dsp-agentic-buying-ttd-yahoo-amazon",
        "title": "CTV 与程序化买方 Agent 进展：TTD、Yahoo DSP 与 Amazon 的真实边界",
        "title_en": "CTV & Programmatic Buying Agents: Progress Across The Trade Desk, Yahoo DSP & Amazon",
        "excerpt": "聚焦 CTV 与效果广告买方侧：TTD 打通 Dstillery 与 Netflix 数据合作，Yahoo DSP 开放 MCP 激活，Amazon Ads Agent 整合全漏斗执行。",
        "excerpt_en": "Tracking buy-side and CTV agentic execution across The Trade Desk, Yahoo DSP, Amazon Ads Agent, and Google DV360.",
        "category": "buy_sell_agent",
        "featured": False,
        "reading_minutes": 5,
        "author_name": "FeedMob Research",
        "published_at": datetime(2026, 11, 19, 10, 0, tzinfo=timezone.utc),
        "players": ["The Trade Desk", "Dstillery", "Netflix", "OptimizeRx", "Yahoo DSP", "Amazon Ads", "Google", "YouTube"],
        "tags": ["CTV", "Programmatic", "The Trade Desk", "Kokai", "Yahoo DSP", "Amazon Ads Agent", "DV360"],
        "source_urls": [
            "https://www.thetradedesk.com/press-room/the-trade-desk-and-dstillery-link-ai-agents-to-build-custom-audiences-mid-campaign",
            "https://www.thetradedesk.com/press-room/netflix-unlocking-new-targeting-and-measurement-capabilities-with-the-trade-desk",
            "https://www.thetradedesk.com/press-room/optimizerx-brings-healthcare-provider-reach-to-programmatic-through-the-trade-desk",
            "https://www.yahooinc.com/press/yahoo-dsp-advances-its-buying-platform-with-new-agentic-ai-capabilities",
            "https://advertising.amazon.com/library/news/amazon-ads-agent",
            "https://developers.google.com/ads/blog/posts/2026/11/manage-responsive-youtube-ads-with-display",
        ],
        "content_md": """## 买方侧：从「静态规则优化」走向「投放中代理协同」

在效果广告与 CTV（联网电视）买方平台上，智能体能力正沿着两条路线演进：一条是 **DSP 内部代理协同与外部 MCP 互操作**，另一条是 **CTV 优质库存的高精度定向与跨渠道测量衔接**。

## 一、The Trade Desk：Ask Koa 代理联动 + CTV 数据合作

- **投放中分钟级构建受众**：The Trade Desk 将 Ask Koa 代理平台与 Dstillery 的 DS-1 连接，让双方 AI 代理可在广告投放过程中直接沟通，把定制受众的构建周期从数天压缩至数分钟（`available`）。
- **Kokai × Netflix 与垂类跨渠道测量**：Netflix 通过 Kokai 开放第一方与第三方数据定向（覆盖逾 400 万个细分受众），同时 OptimizeRx 与 TTD 合作通过 OpenPath 为处方医生（HCP）定向与流媒体电视等渠道的跨渠道比较打基础；需注意的是，Kokai 上的 Netflix DSP 衡量能力仍在推出中（`announced`）。
- **技术组织信号**：联合创始人、前 CTO Dave Pickles 回归并领导 CTO 理事会，将 agentic 能力与 AI 驱动的广告工作流列为重点工程投入。

## 二、Yahoo DSP 与 Amazon Ads Agent：平台级 Agent 路线图

- **Yahoo DSP**：目前已支持经 MCP 连接外部代理参与广告激活与受众发现，其常驻代理可做问题诊断并提出建议或经审批执行纠偏；面向优化、QA 与高级测量的专项代理计划于 2026 年陆续推出。
- **Amazon Ads Agent**：亚马逊宣布将统一广告平台更名为 Amazon Ads Agent，用对话式代理整合赞助广告、全漏斗活动以及展示/视频/音频投放，广告主可自主选择人工、AI 或混合控制模式，DVA+ 计划自 10 月下旬开始上线（`announced`）。
- **Google DV360 API v5（Beta）**：为响应式 YouTube 广告增加可编程增删改能力（`adGroupAds` / `adAssets`），覆盖流内、Shorts 与信息流格式，但仍处公开测试版且暂未覆盖单格式及部分交易类型。

## 三、FeedMob 观察：分辨「已交付能力」与「路线图承诺」

在 CTV 与程序化领域，各家厂商正在加速补齐 Agent 交互层，但 **诊断、激活、受众构建** 已经普遍跑在 **全自动优化与跨平台归因** 前面。跟进厂商动态时，建议始终标明 `available`、`beta` 与 `announced` 的真实边界。""",
        "content_en_md": """## Buy-Side Evolution: Mid-Flight Agent Collaboration & CTV Readiness

On the buy side of programmatic and Connected TV (CTV) advertising, agentic capabilities are advancing along two tracks: **interoperable DSP agents (internal + MCP)** and **high-precision CTV audience & cross-channel measurement links**.

## 1. The Trade Desk: Ask Koa × Dstillery & CTV Data Partnerships

- **Mid-Campaign Audience Building (`available`)**: The Trade Desk linked its Ask Koa agentic platform with Dstillery's DS-1 so AI agents communicate mid-flight to build custom audiences in minutes rather than days.
- **Netflix Kokai & Vertical Cross-Channel Groundwork (`announced`)**: Netflix opened 1P/3P data targeting via Kokai across 4M+ segments (with DSP measurement upcoming), while OptimizeRx partnered with TTD via OpenPath to lay groundwork for comparing HCP campaigns alongside streaming TV.
- **Engineering Leadership Signal**: Co-founder Dave Pickles returned to lead a new CTO Council prioritizing agentic capabilities and AI-driven workflows.

## 2. Yahoo DSP & Amazon Ads Agent

- **Yahoo DSP (`available` + roadmap)**: Supports external agent activation and audience discovery via MCP alongside resident diagnostic agents that recommend or execute approved fixes; optimization, QA, and advanced measurement agents are scheduled across 2026.
- **Amazon Ads Agent (`announced`)**: Unifies sponsored ads, full-funnel campaigns, and display/video/audio under a conversational agent offering manual, AI, or hybrid control, with DVA+ rolling out from late October.
- **Google DV360 API v5 (`beta`)**: Adds programmatic CRUD for responsive YouTube ads across in-stream, Shorts, and in-feed formats while remaining in public beta with format/deal exclusions.

## 3. Editorial Note

Across CTV and DSPs, **audience building, activation, and diagnostics** are shipping ahead of autonomous optimization and cross-channel measurement. Tracking maturity labels alongside every announcement keeps expectations grounded.""",
    },
]


def main():
    created, updated = 0, 0
    with Session.begin() as db:
        url_to_id = {
            row.url: row.id
            for row in db.scalars(select(Item).where(Item.deleted_at.is_(None)))
        }
        for spec in POSTS:
            data = dict(spec)
            urls = data.pop("source_urls", [])
            item_ids = []
            for u in urls:
                iid = url_to_id.get(u)
                if iid and iid not in item_ids:
                    item_ids.append(iid)
            existing = db.scalar(select(BlogPost).where(BlogPost.slug == data["slug"]))
            if existing is None:
                post = BlogPost(
                    **data,
                    source_item_ids=item_ids,
                    status="published",
                    published_by="seed_blog",
                )
                db.add(post)
                db.flush()
                db.add(Audit(actor="seed_blog", action="post.seed", entity_id=post.id, snapshot={"slug": post.slug}))
                created += 1
            else:
                if not existing.source_item_ids and item_ids:
                    existing.source_item_ids = item_ids
                    updated += 1
    print({"created": created, "updated": updated})


if __name__ == "__main__":
    main()
