# GTM + GA4 接入与验收（AI-3102）

本站统计回答：访问从哪里来、打开了哪篇文章、有没有点击原文资料。

## 已有配置

- 正式站：`https://agentic-ads.techmob.net/`
- GA4：`G-XSGR316HS7`，属性 `567201865`，网站数据流 `16473989136`。
- GTM：`GTM-TVFLK72R`，账号 `6410267256`，容器 `301213438`。
- [GA4](https://analytics.google.com/analytics/web/#/a418473812p567201865/reports/intelligenthome)
- [GTM 工作区](https://tagmanager.google.com/#/container/accounts/6410267256/containers/301213438/workspaces/2)
- 已准备的[未发布 GTM 版本 2](https://tagmanager.google.com/#/versions/accounts/6410267256/containers/301213438/versions/2)：`AI-3102 — page views and source clicks`。发布前需完成正式站 Preview/DebugView 验收。

网站由 Kaz 按既有应用发版流程部署。此改动不包含数据库迁移。

## Kaz 发版时配置

```dotenv
PUBLIC_URL=https://agentic-ads.techmob.net
GTM_CONTAINER_ID=GTM-TVFLK72R
```

`GTM_CONTAINER_ID` 默认空字符串：开发与预发环境保持为空。设置 ID 后仍需当前页面 origin 与 `PUBLIC_URL` 一致才加载容器。只在公开首页、栏目列表和 `/post/{slug}` 中加载，管理、登录、OAuth/MCP 页面不加载。

容器使用 Google 后台提供的统一安装方式。`analytics.js` 在加载容器前初始化 `dataLayer`，排入全局 `send_page_view=false` 和 `js` 命令。浏览统一由成功渲染后的事件驱动。保留既有 Logo 和品牌代码；本 PR 可与品牌文案 PR 分别合并。

## 事件口径

| 网站事件 | GA4 事件 | 时机 |
| --- | --- | --- |
| `aa_page_view` | `page_view` | 内容及浏览器标题成功显示后 |
| `aa_source_click` | `source_click` | 文章正文中的外部资料链接、参考来源链接被点击 |

- 同一页重复渲染、搜索输入、目录锚点不新增浏览；刷新是新加载，访问另一页或另一语言版本新增浏览，前进/后退按成功显示的页面计数。
- 请求取消、加载失败和不存在的文章不记成功浏览；导航开始后暂停旧文章的出处上下文，防止把旧文章的点击算到新 URL。
- 文章 ID 用公开 API 的 `post.id`；首页和列表明确置空。每次浏览清空上一次出处字段，避免 dataLayer 的持久值串到其他页面。
- 首次访问保留入口 UTM/广告归因参数；之后 `page_referrer` 是上一成功页面。初始外部 referrer 去掉查询和 fragment。页面地址仅保留 `lang`、`section` 和已列明的渠道参数。
- 单份委托监听同时支持正文和参考来源区，点击链接内图标也有效。主键点击和中键点击分别记录一次，不拦截正常打开链接。

| 字段 | 含义 |
| --- | --- |
| `page_location`, `page_title`, `page_referrer` | 当前地址、最终标题、上一成功页面/初始来源 |
| `article_id`, `content_language`, `page_type` | 文章 ID、zh/en、home/archive/article |
| `link_url`, `source_host`, `link_position` | 出处路径、域名、body/references |
| `source_id` | 对应公开 `cited_signals` 的条目 ID；未收录正文链接使用 `body-N` |

出处地址仅发送 origin + pathname，去掉查询和 fragment，且 `link_url` 最多 100 字符。需要完整长链接或查询型原文地址时，结合 `article_id`、语言和 `source_id` 在公开文章中回查原始链接；`body-N` 为该语言正文渲染后的第 N 个链接。首次报告验收需检查这一回查路径。

## GTM 配置

`deploy/analytics/gtm-ai3102.json` 为此次配置的可审阅导入文件。使用“合并”，保留既有目的地；先看预览中的新增/修改/删除明细，再确认。

- `AA - GA4 page_view`：将 `aa_page_view` 映射为 GA4 `page_view`。
- `AA - GA4 source_click`：将 `aa_source_click` 映射为 GA4 `source_click`。
- 两个自定义触发器都要求 `Page Hostname = agentic-ads.techmob.net`。
- 10 个 `AA - …` dataLayer 变量映射上表参数。
- 保留既有 Google Analytics 目的地 `G-XSGR316HS7`，不再重复安装独立 GA4 脚本。
- 容器的自动历史检测、通用出站检测关闭。GA4 增强型衡量中的“历史记录事件判断的页面更改”“出站点击”也需保持关闭。

配置已保存为未发布版本 2；Kaz 发版后，用 Preview/DebugView 验证，再由 Rachel 发布容器版本。仅部署网站代码、未发布新容器时，普通访问不会发送这两个业务事件。

## GA4 报表准备

在“管理 → 自定义设置”登记事件级维度：`article_id`（文章 ID）、`content_language`（内容语言）、`source_host`（出处域名）、`link_position`（链接位置）、`source_id`（出处标识）、`page_type`（页面类型）。URL、标题及会话来源使用标准维度。

- 来源：流量获取，查看 Session source / medium 和 Session campaign。
- 哪篇被看：网页和屏幕，结合文章地址、标题及内容语言。
- 哪个出处被点：探索中过滤 `event_name=source_click`，查看事件数、文章、出处域名/标识和 Link URL。
- 新维度需要有数据并完成处理后才能用于完整报表；调试验证与正式报表回查分别记录。

## 发版后验收

用新会话直接打开文章 A：

```text
https://agentic-ads.techmob.net/post/ai-article-20261202-2218a6?lang=zh&utm_source=internal&utm_medium=qa&utm_campaign=ai3102_setup
```

1. GTM Preview 连接正式站，确认容器加载且 `send_page_view=false` 生效；核对 GA4 自动历史浏览保持关闭。
2. 打开 A → 从站内打开 B → 点击 B 的一个参考来源。DebugView 核对两次 `page_view`、一次 `source_click`，B 的点击归属和出处正确。
3. 刷新、返回/前进、切换语言分别检查浏览次数。目录锚点不新增浏览。再检查正文 PDF 等长链接的回查方式。
4. 在 Preview 中确认所有参数和标签触发次数，再发布 GTM 版本。
5. 用一次正常非调试会话复查，稍后在报表回查 `internal / qa`、`ai3102_setup` 和文章数据。测试流量单独标注，不提前启用永久排除过滤器。
6. 把站点提交、容器版本、测试时间、URL、事件计数、DebugView 及报表结果回填 AI-3102。完成正式站与报表验收后再关闭工单。

## 本地验证

```sh
node --test tests/test_analytics.mjs
node --check app/static/blog.js
```

Node 测试覆盖 2 浏览+1 点击、UTM 与 referrer、重复渲染、锚点、语言/返回、导航中暂停点击、非文章上下文清空、环境限制及统计失败不影响阅读。浏览器本地预览使用公开只读文章 API；正式站收数仍以发版后的 Preview/DebugView 为准。

参考：[Google 手动浏览](https://developers.google.com/analytics/devguides/collection/ga4/views)、[dataLayer](https://developers.google.com/tag-platform/tag-manager/datalayer)、[GTM 导入与导出](https://support.google.com/tagmanager/answer/6106997?hl=en)。
