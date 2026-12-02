# agentic-ads-intake · 广告智能体观察室

FastAPI + PostgreSQL + 独立 Worker 的智能体广告信息供给系统。管理页、REST API、MCP 共用业务规则。博客成稿与发布由 AI-2988 父单承接。

- 来源适配修复与逐项验证：[docs/SOURCE-REPAIR-20261124.md](docs/SOURCE-REPAIR-20261124.md)
- 正式域名：https://agentic-ads.techmob.net

## 对外站点

公开前端是已发布专栏博客，无需登录：

- 首页与文章：https://agentic-ads.techmob.net/ ，专栏 `/post/{slug}`，RSS `/feed.xml`
- 搜索引擎抓取规则见 `/robots.txt`；匿名访客只能读取已发布文章接口（`/api/public/posts`、`/api/public/overview`、`/feed.xml`）

选题池、信源、信号雷达、玩家图谱和发布操作在内部控制面板中完成，不在对外导航中展示。

## 运营文档

- 接口与父单对接：[docs/API.md](docs/API.md)
- 部署、备份与回滚：[docs/OPERATIONS.md](docs/OPERATIONS.md)
- 现状与验收：[docs/ACCEPTANCE.md](docs/ACCEPTANCE.md)
- 原清单逐项证据：[research/VERIFICATION.md](research/VERIFICATION.md)
- 工单：https://mobius.feedmob.com/issue/AI-2993

## 运行规则

- 人通过 Google 登录；服务端验证签名、audience、issuer、过期时间和 `hd=feedmob.com`。FeedMob 成员均为管理员。
- 只有 `APPROVER_EMAIL` 对应的浏览器登录用户可以批准来源、拒绝来源、确认预算。MCP/API 凭证不能代替本人批准。
- 新来源只会成为建议。更改地址或采集方式、恢复删除来源，都需要重新批准。
- 自动采集默认工作日北京时间09:00；来源发现默认周一09:00、最多5次搜索与10个建议。初始均关闭，管理页可调整。
- 来源发现使用 Brave Search；发现结果不自动订阅。新来源集中在管理页待批准列表，未批准来源不会进入采集。按用户决定，不接入Slack提醒。
- 官方 RSS/Atom、HTML 栏目和仓库版本记录支持自动采集；社媒登记为手动模式。登录墙、动态内容、PDF等无法解析时明确记录缺口。
- 原文支持、分类与双语内容通过结构校验，且证据摘录须存在于实际读取的文本中，才生成候选。机器核对不代表人工审核或实际投放效果验证。
- 候选、略过、人工修改及删除记录不会被后续采集覆盖。版本记录内容变化产生独立快照；修改均留审计记录。

## 成本试运行

确认预算前，整个数据库生命周期内最多5次模型调用、5次搜索调用，失败也计数；新建任务不能重置限额。

可先测 token 用量再补计价。未配置单价时费用为 `null`，界面显示“未定价”，不会当作零费用。配置真实单价后，指定审批人确认预算会给历史试运行用量补估算并保留计价依据。仍有未定价调用、模型实测未完成时不能确认预算；启用来源发现还需完成搜索实测。

预算确认后，调用前通过数据库锁预留输入上界与输出额度。失败或无法取得用量时保留预留；额度不足则排队。费用依据供应商配置单价估算，最终账单以供应商记录为准。API兼容模型的隐藏计费规则或错误单价会影响估算，需在启用前核对。

## 本地开发

需要 Python 3.14、PostgreSQL 17。生产依赖锁定在 `requirements.lock`。

```sh
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.lock
.venv/bin/pip install 'pytest>=8,<10' 'pytest-asyncio>=1,<2'
# 设置 DATABASE_URL 指向自己的开发数据库
.venv/bin/alembic upgrade head
.venv/bin/python -m scripts.seed
.venv/bin/python -m scripts.import_research
ENVIRONMENT=development DEV_LOGIN=true PUBLIC_URL=http://localhost:8000 \
  .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
# 另一终端运行 Worker，预算未确认时不会启用定时任务
.venv/bin/python -m app.worker
```

开发登录仅接受 `development` 环境与固定本机 Origin，生产配置明确关闭。不要通过修改生产配置开放开发登录。

若本机代理 DNS 返回 `198.18.*` 等保留地址，默认抓取器会拒绝。可明确设置 `PUBLIC_DNS_MODE=cloudflare_doh`，通过固定公网解析器获取真实地址并保持地址校验、DNS固定与TLS验证；Linux服务器默认使用系统DNS。

## 自动化验证

测试必须使用名称以 `_test` 结尾的专用 PostgreSQL 数据库；测试会清空该库的应用表。

```sh
TEST_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:PORT/intake_test \
  .venv/bin/pytest -q
.venv/bin/alembic check
node --check app/static/app.js
```

真实客户端烟测使用临时只读凭证，结束后撤销；Claude配置隔离在临时目录，Codex使用单次配置覆盖，不改用户已有MCP配置。Codex测试会使用当前已登录账号的模型会话。

```sh
.venv/bin/python -m scripts.client_smoke --client codex
.venv/bin/python -m scripts.client_smoke --client claude-code
```

## 公开仓库说明

此仓库提供应用代码、依赖锁定文件、数据库迁移、测试、部署模板和文字文档。服务器环境配置、凭证、数据库备份、运行数据、聊天记录及内部页面截图不包含在仓库中。运维文档中的登录主机和共用主机的其他应用域名已替换为示例；部署前应设置自己的值。

最新验证（2026-11-24）：七个官方 HTML 来源完成修复，逐源各抽查三篇原文，21/21 通过；91 条线索入库，重复采集新增 0 条。原有五个自动来源复查通过。测试与验证的时间、范围及限制见来源修复报告。
