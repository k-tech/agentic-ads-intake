# 部署与维护

## 当前部署

SSH：`ssh -i ~/.ssh/id_ed25519 ubuntu@intake-host.example.com`。

代码位于 `/srv/feedmob-intake/releases/20261124-sources-v2`；`/srv/feedmob-intake/current` 指向当前版本；配置与备份位于 `/srv/feedmob-intake/shared`，目录仅部署用户可访问，`.env`权限600。

Docker Compose项目名 `feedmob-intake`。API只绑定`127.0.0.1:8093`；PostgreSQL不映射主机端口。沿用主机现有Caddy，独立站点反代到8093；原Caddyfile备份为`/etc/caddy/Caddyfile.ai2993-20261123.bak`。

通用Compose提供`standalone-proxy` profile，仅适用于没有既有80/443代理的新机器。当前服务器不要启用该profile。

主机为多个应用共用：本站配置放在 `/etc/caddy/sites.d/agentic-ads.caddy`，主配置须保留 `import /etc/caddy/sites.d/*.caddy`。其他应用部署时不得用单站点配置覆盖整个 `/etc/caddy/Caddyfile`。修改后先执行 `sudo caddy validate --config /etc/caddy/Caddyfile`，再 reload，并分别检查本站与其他应用的 HTTPS。

2026-11-23 15:01（北京时间），一次使用 部署维护者 公钥的远程会话在处理 另一应用 访问日志时整份覆盖主配置并 reload，导致本站 TLS 握手失败；无法仅凭密钥确定具体操作者或智能体。15:22 恢复服务，15:29上线启动/重新加载检查和配置文件监视，拒绝并恢复缺少现有域名或上游端口错误的配置。两个站点分别位于 `sites.d/agentic-ads.caddy` 和 `sites.d/other-app.caddy`。后续必须使用 `sudo systemctl reload caddy`，不要绕过保护直接运行 `caddy reload`。完整证据、测试与回滚见 [故障调查](CADDY-INCIDENT-20261123.md)。

## 配置

复制`.env.example`并填写。配置文件不进入源代码包或镜像。Google GSI仅需要Web Client ID，无需Client Secret；Google Console的JavaScript Origin须包含完整HTTPS域名。

| 环境变量 | 用途 |
|---|---|
| `DATABASE_URL`、`POSTGRES_PASSWORD` | 专用PostgreSQL连接；密码须与URL一致 |
| `PUBLIC_URL`、`DOMAIN` | 完整HTTPS Origin与站点域名 |
| `GOOGLE_CLIENT_ID` | 已登记该Origin的Google Web Client ID |
| `APPROVER_EMAIL` | 唯一来源批准人与预算确认人 |
| `MODEL_BASE_URL`、`MODEL_NAME`、`MODEL_API_KEY` | OpenAI兼容`/chat/completions`；当前模型名称由部署配置指定 |
| `MODEL_REQUEST_TIMEOUT`、`MODEL_SOURCE_CHAR_LIMIT` | 默认120秒、6,000字符；优先选择智能体广告相关段落 |
| `MODEL_MAX_OUTPUT_TOKENS` | 默认6000；推理模型需要为最终JSON留足额度 |
| `MODEL_INPUT_USD_PER_MILLION`、`MODEL_OUTPUT_USD_PER_MILLION` | 实际供应商单价，未确认时保持未设置 |
| `BRAVE_API_KEY`、`SEARCH_USD_PER_QUERY` | 来源发现和每次查询估价 |
| `TIKHUB_API_KEY`、`TIKHUB_REDDIT_USD_PER_REQUEST` | Reddit 版块采集需配置 API Key 及接口单次估价 |
| `TAVILY_API_KEY` | “效果”页的同题搜索；不设则后台不自己搜，只显示客户端上传的结果 |
| `GSC_SERVICE_ACCOUNT_B64` | “效果”页的 Google AI 展示和收录检查；服务账号 JSON 文件的 base64（一行）。不设则不取 |
| `PERFORMANCE_SITE_URL` | “效果”页统计的站点，默认 `https://agentic-ads.techmob.net`，须与 Search Console 里的网址前缀资源一致 |
| `RIVALS_ENABLED` | “竞争对手”页是否每 6 小时读取一次对手网站，默认 false |
| `PUBLIC_DNS_MODE` | 默认system；仅合成DNS环境可显式改cloudflare_doh |

更新配置后：

```sh
cd /srv/feedmob-intake/current
docker compose up -d api worker
```

## 初次启动与更新

```sh
docker compose config --quiet
docker compose build api
docker compose up -d db migrate api worker backup
docker compose exec -T api python -m scripts.seed
docker compose exec -T api python -m scripts.import_research
curl -fsS http://127.0.0.1:8093/health
```

迁移独立运行并阻止API在迁移失败时启动；应用启动不会自行建表。初始化来源均待批准，不会打开排程。不要用`docker compose down -v`更新，数据库保存在独立卷。

macOS打包必须排除AppleDouble资源文件，否则Alembic会把`._*.py`当迁移读取：

```sh
COPYFILE_DISABLE=1 tar --no-xattrs --exclude='._*' --exclude=.venv \
  --exclude=.runtime --exclude=.env --exclude=__pycache__ \
  --exclude=.pytest_cache --exclude=backups -czf release.tgz .
```

新版本放入独立release目录，复用shared配置与备份；先备份、构建带版本标签的镜像、运行兼容迁移，再切current并重建API/Worker。检查健康、登录、MCP和任务后保留上一版本。

## 成本试运行与启用

在 TikHub 账号核对 [Reddit 版块 Feed 接口](https://docs.tikhub.io/369454694e0)的实际单价后，将 Key 和单价写入服务器共享 `.env`，重建 Worker。编辑并批准需要采集的信源，将采集方式设为 `Reddit（TikHub）`。每次采集每个已批准版块请求一页最新帖子，用量记入 `reddit`。原帖以 Reddit 链接去重，入选题池后由现有流程核验分类。HTTP 或响应格式异常会显示在信源的最近错误中。

1. 检查模型、搜索连接和单价。先处理5次以内的模型调用与5次以内的搜索调用，未知费用保持null。
2. `scripts.pilot --limit 1`只排入一次受限内容测试，不批准来源；不要为测试重置Usage记录或调用计数。
3. 若输出达到长度上限，先检查`pricing_basis.finish_reason`与token用量，调整服务配置后在剩余试运行限额内重试。
4. 管理页检查证据、双语内容和实际调用用量；配置正确单价后由指定审批人确认预算。
5. 批准所需来源，再按需开启采集和发现排程。搜索服务未配置时保持来源发现关闭；来源审批只在网站内处理。

## “效果”页的取数

- Worker 每天北京时间 9:00 之后跑一次 `performance` 任务，记录在“采集记录”。只有配置了 `TAVILY_API_KEY` 或 `GSC_SERVICE_ACCOUNT_B64` 才会排程；不调用模型，所以不受模型预算和“确认预算”限制。
- Tavily：每篇文章两种问法各搜一次（basic，1 credit/次）。专题每 7 天重搜，日报只在有题目后搜一次。50 篇文章每月约 300 credits。问题和一句话总结由客户端上传（`prompt` 记录），没有题目的文章不搜。额度用完、密钥失效或连续失败 3 次，当天停止，旧数据保留；原因（如 `HTTP 432`）写在“采集记录”和 Worker 日志里。配置后由服务器搜，客户端脚本会查 `server_jobs.tavily`，不再重复搜。
- Search Console：需先在 Google Cloud 项目启用 Search Console API、建服务账号，再由资源所有者在 Search Console 的“用户和权限”把服务账号邮箱加为用户（网址检查需要完整权限）。每天取 AI 功能的展示和点击；没收录的文章每 7 天复查，已收录的每 30 天复查。中断后恢复，会从上次成功的日期往前 10 天补取。AI 功能的数据用 `scope: generativeAi` 查询，尚未用真实账号验证，首次运行后请和 Search Console 网页上的数对一遍。
- 首次取到 Search Console 接口数据后，手工抄录的展示数（`variant=manual`）不再显示。
- 其余数据（浏览量、各家 AI 的回答和收录检查）由客户端用写权限凭证调用 `POST /api/v1/performance/records` 上传，见 `docs/API.md`。
- 回滚到没有这个页面的版本前，先清掉 `TAVILY_API_KEY` 和 `GSC_SERVICE_ACCOUNT_B64`，并确认没有排队或运行中的 `performance` 任务：旧版会把它当成普通采集来跑，可能产生模型费用。新表可以留着，旧版不读。

## “竞争对手”页的读取

- 设 `RIVALS_ENABLED=true` 后，Worker 每 6 小时跑一次 `rivals` 任务。只读公开网页，不调用模型和付费接口。盯哪几家、各自的网址清单在 `app/rivals.py` 的 `RIVALS`，增减网站改这里。
- 做法：读网站地图（ppc.land 读 RSS，断档时翻文章列表页补齐），和上次存下的网址比较，得到新文章、旧文章更新、下线和新增页面；新的和改过的文章会打开正文，记下标题、小标题、字数、有没有常见问答和表格。首页、价格页、`robots.txt`、`llms.txt` 每次和上次比较。
- 每家每次最多打开 120 个页面，间隔 0.5 秒，请求不带公司名。一家连续 5 个页面打不开，或者读满 8 分钟，就停下等下次；没读完的更新会留到下次，不会丢。读不到的文章隔 6 小时到 7 天再试。第一次运行只作为比较的起点；要读的旧文章较多，前两三天数字会陆续补齐，页面会写明还差多少篇。
- 文章按实际上线的时间计：上次检查时还没有、这次才出现的，不会算到更早的日期。有的网站页面上写的是写稿日期，会另外标出来。
- 某个网站读不到时，页面保留旧数据并写明原因，其他网站不受影响。返回校验页或空白页时按没读到处理，不会记成改版。对方改版导致清单地址失效时，改 `RIVALS` 里的地址。
- 服务器能不能直接读到这五家还没有验证：开发时网页是用浏览器读的。首次运行后请看“采集记录”里的 `failed`、`unreadable`；ppc.land 对普通程序有访问校验，最可能读不到。
- 回滚到没有这个页面的版本前，先设 `RIVALS_ENABLED=false`，并确认没有排队或运行中的 `rivals` 任务，原因同上面的 `performance`。

## 备份与恢复

备份容器每天产生一个PostgreSQL自定义格式文件，先写partial，验证目录后原子更名，保留14天；`last-success.txt`记录成功时间。备份位于shared/backups，权限只给部署用户。当前为同机备份；需要独立灾备时另接异地存储。

手动备份（推荐发布前执行）：

```sh
umask 077
docker compose exec -T db pg_dump -U intake -d intake -Fc \
  > /srv/feedmob-intake/shared/backups/intake-before-release.dump
```

恢复先在新数据库验证，不覆盖生产：

```sh
docker compose exec -T db createdb -U intake intake_restore_check
docker compose exec -T db pg_restore -U intake -d intake_restore_check --exit-on-error \
  < /srv/feedmob-intake/shared/backups/intake-before-release.dump
docker compose exec -T db psql -U intake -d intake_restore_check \
  -c 'select count(*) from items; select count(*) from sources;'
```

恢复检查库含原数据和凭证摘要，应保持内网隔离。正式恢复前停API/Worker，保留当前库的另一份备份，再由维护人员确认目标。恢复后检查排程状态，不能因恢复误启用付费任务。

## 回滚与巡检

- 应用回滚：停Worker，切回上一release与镜像标签，再启动API/Worker；数据库只在确认迁移向后兼容时保留。当前迁移为新增字段和放宽试运行费用空值。
- 需要数据库回滚时，优先恢复发布前备份到新库并验证，再修改连接，保留旧库。不要直接在生产运行破坏性downgrade。
- `docker compose ps`、`docker compose logs --tail 100 api worker`检查进程。任务页面区分source_failed、model_failed、waiting_budget。
- Worker用PostgreSQL会话锁限制单实例；重启后把未完成任务重新排队，内容幂等，未知调用费用不会清零。外部服务无法保证“恰好一次计费”，重试仍计入限额。
- 抓取失败最多3次，模型尝试最多3次；处理异常后可在管理页重试未人工编辑的条目，调用仍受预算限制。
- 服务凭据只在环境配置中；日志不输出Authorization或模型提示全文。不要把`.env`、数据库备份、客户端令牌放入工单或Git仓库。

## 2026-11-24 来源适配更新

发布 `20261124-sources-v2` 修复 7 个官方 HTML 来源，具体逐源验证、抽查原文和回滚见 [来源修复报告](SOURCE-REPAIR-20261124.md)。来源地址与审批状态保持原值；来源列表和站内公开接口均经现有安全抓取器读取。
