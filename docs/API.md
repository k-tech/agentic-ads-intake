# 接口与 AI-2988 对接

## 认证与版本

REST 前缀 `/api/v1`；远程 MCP 为 `/mcp`，Streamable HTTP、stateless。生产域名 `https://agentic-ads.techmob.net`。`/docs`、`/redoc` 与 `/openapi.json` 仅在非生产环境（如 `ENVIRONMENT=development` 或测试）开放，生产环境关闭。

浏览器使用 HttpOnly/SameSite Session Cookie，写操作同时验证 Origin 与 `/api/v1/me` 返回的 CSRF 值。Agent 使用 `Authorization: Bearer …`；令牌只显示一次，数据库只保存摘要，可选择只读或读写权限。

修改与删除/恢复操作必须传当前 `version`。冲突返回409；读取最新记录后由调用方重新决定修改，不自动覆盖。MCP业务错误通过工具错误返回，读取工具带只读注解；不会暴露批准或预算确认工具。

## REST 操作

| 路径 | 方法与用途 |
|---|---|
| `/sources` | GET：按状态/回收站列来源；POST：提交来源建议 |
| `/sources/{id}` | PATCH：修改名称、地址、采集方式、推荐理由 |
| `/sources/{id}/{action}` | POST：approve/reject/pause/resubmit/delete/restore，携带version |
| `/sources/{id}/checked` | POST：标记手动/社媒来源已完成一次外部巡检，更新 `last_success_at` |
| `/items` | GET：q/category/status/source_id/deleted/since/limit/offset 查询；POST：带正文入库（跳过服务器抓取，自动去重并可选触发内置 AI 核验） |
| `/items/{id}` | GET：读取；PATCH：编辑双语内容、分类、状态、日期、玩家等 |
| `/items/{id}/{action}` | POST：delete/restore/retry；人工编辑过的内容不会自动重新处理 |
| `/runs`、`/runs/{id}` | GET任务记录；POST创建 collection/discovery/pilot/import 任务 |
| `/settings` | GET读取配置；PUT版本化更新排程、搜索限额、预算、重试次数 |
| `/stats`、`/usage`、`/audit` | GET统计、最近500条用量、最近200条变更；审计可按entity_id筛选 |
| `/keys`、`/keys/{id}` | 浏览器管理员创建、列出、撤销客户端凭证 |
| `/posts`、`/posts/draft-from-items`、`/posts/{id}/{action}` | 博客草稿管理与人工发布/撤回/归档/删除恢复 |
| `/api/public/posts`、`/api/public/posts/{slug}`、`/api/public/overview`、`/feed.xml` | 对外博客只读接口，无需登录。仅返回已发布成稿（overview 不含信号、信源或玩家列表）；草稿与未发布内容不可见 |
| `/api/public/signals`、`/api/public/sources` | 内部只读接口，需 FeedMob 登录或有效凭证；不是对外博客的一部分 |
| `/performance`、`/performance/{slug}` | GET：“效果”“竞争对手”两页的逐篇数据和网站汇总；单篇的搜索结果、AI 回答和历史 |
| `/rivals` | GET：“竞争对手”页盯住的网站近 14 天的新文章、旧文章更新、下线、新增页面，以及首页、价格页、爬虫规则的改动；附本站同期发文用于对比 |
| `/performance/records` | POST：写权限凭证批量上传测量结果或删除作废的，每次各最多500条、请求体不超过1MB，见下文 |
| `/export` | GET分页JSON，最多100条，提供schema_version、sources、items、total、next_offset |

创建任务必须带稳定 `idempotency_key`。响应丢失后沿用原键重试；不要为同一次操作生成新键。任务受预算和权限约束，试运行前的付费任务只允许指定审批人通过浏览器触发。

来源模式有 `rss`、`html`、`github`、`manual` 和 `reddit`。`reddit` 使用 TikHub 读取公开版块，来源地址格式为 `https://www.reddit.com/r/adops/`。状态为 `proposed`、`approved`、`rejected`、`paused`。来源发现先保存为 `proposed`，管理员可在批准前检查具体栏目、RSS 或版块地址。

条目分类：`platform`、`protocol`、`buy_sell_agent`、`mcp_tools`、`market_map`。状态：`needs_verification`、`candidate`、`dismissed`、`archived`，另有软删除时间。

## 条目契约

- `title` 为取得的原文标题；尚未取原文的研究线索明确标注原主张与核验结论。
- `url` 为直接证据链接。`published_at` 只存明确时区的时间，`published_date` 可保留只精确到日的日期；未知留空。`collected_at` 单独记录采集时间。
- `summary_zh/en` 为来源事实摘要；`angle_zh/en` 为选题判断，两者分开。
- `verification=machine_source_grounded` 代表模型输出通过结构和原文摘录匹配检查；`research_observation` 为人工/Agent研究线索；`human_edited` 表示被人工或客户端编辑，不意味着系统自动核实其全部内容。
- `evidence` 为原文摘录；`players`、`tags` 为列表，`maturity` 仅在来源明确支持时记录announced/beta/release_candidate/available。
- `manually_edited=true` 后采集器不覆盖该记录。`version`、`updated_at` 用于编辑与复查；`dedupe_key` 区分同一版本记录页面的不同内容快照。
- 全文暂存字段不通过默认API/MCP导出。默认列表不返回软删除项；恢复时仍使用当前版本。

父单可用 `/export` 接收结构化数据，沿next_offset取完所有页；分页读取期间数据可能变化，需要一致快照时应在暂停写入的维护窗口导出。候选内容仍需由父单完成成稿与发布审批。

## 文章效果数据

`POST /api/v1/performance/records`，请求体 `{"records": [...]}`。每条含 `kind`、`engine`、`variant`、`slug`、`ref`、`measured_at`（带时区）和 `data`。`kind+engine+variant+slug+ref` 相同的记录会被覆盖，不会重复计数，因此同一批可以安全重传。任何一条不合格或文章不存在，整批不写入。网关限制请求体 1MB（`deploy/host-caddy.caddy`），搜索结果和 AI 回答一条约 4KB，请按大小分批。

要撤回作废的记录，在同一个请求体里放 `"remove": ["kind:engine:variant:slug:ref", ...]`，空字段留空（如 `answer:claude::<slug>:<ref>`）。返回 `{"saved": n, "removed": n}`。不能公开的问题写成 `[withheld]`：服务器不拿它去搜，页面会说明题目不展示。

| kind | engine / variant | data |
|---|---|---|
| `prompt` | — | `question`、`summary`：服务器每周拿去搜索的两句话 |
| `search` | `tavily` / `question` 或 `summary` | `query`、`results[]`（`url`、`title`、`score`，按名次，最多20条）；名次由服务器计算 |
| `index` | `google`、`bing`、`chatgpt`、`claude`、`muse`、`tavily`、`brave` | `found`，可选 `rank`、`pages`（`en`/`zh`）、`method`、`note` |
| `answer` | `claude`、`codex`、`muse`、`copilot` 等 | `question`、`sources`（回答引用的网址）、`seen`（只在搜索结果里出现的网址，不算引用） |
| `citation` | 同上 | 单次发现的引用，不计入“问了几次” |
| `views` | — | 某一天的 `views`、`start`、`end`；没人看的日子传 0，日志不全的日子不要传，页面会写明那天没算 |
| `exposure` | `google_ai` / `manual` | 手工抄录的 `impressions`、`clicks`、`start`、`end`；`daily` 由服务器写入 |
| `sync` | `google_self_test` | 我们自己向 Google 提问的日期（太平洋时间），用来区分自测带来的展示 |

## MCP 客户端

工具：`list_sources`、`propose_source`、`update_source`、`mark_source_checked`、`search_items`、`get_item`、`ingest_item`、`update_item`、`archive_record`、`create_run`、`get_run`、`get_stats`、`get_usage`、`export_items`、`list_posts`、`get_post`、`create_post_draft`、`update_post_draft`。

### OAuth 2.0 授权码接入（推荐）

`/mcp` 支持标准 MCP OAuth 2.0 授权码 + PKCE（`S256`）流程：
- 受保护资源元数据：`/.well-known/oauth-protected-resource`
- 授权服务器元数据：`/.well-known/oauth-authorization-server`
- 动态客户端注册：`POST /oauth/register`
- 授权确认页：`GET/POST /oauth/authorize`（使用 FeedMob Google Workspace 登录）
- 令牌交换与刷新：`POST /oauth/token`、`POST /oauth/revoke`
- 设备码授权（RFC 8628 Device Code Flow，对齐 Keystone）：客户端调用 `POST /oauth/device_authorization` 取得 `device_code` 与 8 位 `user_code`（`ABCD-EFGH`，10 分钟有效），用户打开 `/device` 输入验证码并允许连接，客户端轮询 `POST /oauth/token`（`grant_type=urn:ietf:params:oauth:grant-type:device_code`）换取 `access_token`（12 小时）与 `refresh_token`（30 天）。

Codex CLI：
```sh
codex mcp add feedmob-intake --url https://agentic-ads.techmob.net/mcp
codex mcp login feedmob-intake
```

Claude Code：
```sh
claude mcp add --transport http feedmob-intake https://agentic-ads.techmob.net/mcp
```

ChatGPT 自定义连接器可直接填写 `https://agentic-ads.techmob.net/mcp` 并启用 OAuth 登录。旧版静态 Bearer Token 仍可作为无头脚本备用，并在控制面板「接入管理」统一吊销。
