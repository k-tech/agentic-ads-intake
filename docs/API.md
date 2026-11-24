# 接口与 AI-2988 对接

## 认证与版本

REST 前缀 `/api/v1`；远程 MCP 为 `/mcp`，Streamable HTTP、stateless。生产域名 `https://agentic-ads.techmob.net`。运行中的完整请求模型见 `/docs` 与 `/openapi.json`。

浏览器使用 HttpOnly/SameSite Session Cookie，写操作同时验证 Origin 与 `/api/v1/me` 返回的 CSRF 值。Agent 使用 `Authorization: Bearer …`；令牌只显示一次，数据库只保存摘要，可选择只读或读写权限。

修改与删除/恢复操作必须传当前 `version`。冲突返回409；读取最新记录后由调用方重新决定修改，不自动覆盖。MCP业务错误通过工具错误返回，读取工具带只读注解；不会暴露批准或预算确认工具。

## REST 操作

| 路径 | 方法与用途 |
|---|---|
| `/sources` | GET：按状态/回收站列来源；POST：提交来源建议 |
| `/sources/{id}` | PATCH：修改名称、地址、采集方式、推荐理由 |
| `/sources/{id}/{action}` | POST：approve/reject/pause/resubmit/delete/restore，携带version |
| `/items` | GET：q/category/status/source_id/deleted/since/limit/offset 查询 |
| `/items/{id}` | GET：读取；PATCH：编辑双语内容、分类、状态、日期、玩家等 |
| `/items/{id}/{action}` | POST：delete/restore/retry；人工编辑过的内容不会自动重新处理 |
| `/runs`、`/runs/{id}` | GET任务记录；POST创建 collection/discovery/pilot/import 任务 |
| `/settings` | GET读取配置；PUT版本化更新排程、搜索限额、预算、重试次数 |
| `/stats`、`/usage`、`/audit` | GET统计、最近500条用量、最近200条变更；审计可按entity_id筛选 |
| `/keys`、`/keys/{id}` | 浏览器管理员创建、列出、撤销客户端凭证 |
| `/export` | GET分页JSON，最多100条，提供schema_version、sources、items、total、next_offset |

创建任务必须带稳定 `idempotency_key`。响应丢失后沿用原键重试；不要为同一次操作生成新键。任务受预算和权限约束，试运行前的付费任务只允许指定审批人通过浏览器触发。

来源模式：`rss`、`html`、`github`、`manual`。状态：`proposed`、`approved`、`rejected`、`paused`。来源发现会把建议先放入proposed，管理员应在批准前检查具体栏目/RSS地址。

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

## MCP 客户端

工具：`list_sources`、`propose_source`、`update_source`、`search_items`、`get_item`、`update_item`、`archive_record`、`create_run`、`get_run`、`get_stats`、`get_usage`、`export_items`。

Codex配置（环境变量保存令牌）：

```toml
[mcp_servers.feedmob-intake]
url = "https://agentic-ads.techmob.net/mcp"
bearer_token_env_var = "FEEDMOB_INTAKE_TOKEN"
default_tools_approval_mode = "writes"
```

Claude Code项目配置：

```json
{"mcpServers":{"feedmob-intake":{"type":"http","url":"https://agentic-ads.techmob.net/mcp","headers":{"Authorization":"Bearer ${FEEDMOB_INTAKE_TOKEN}"}}}}
```

本轮未实现ChatGPT自定义连接器所需OAuth服务；浏览器的Google登录与MCP静态凭证是两种独立接入方式。
