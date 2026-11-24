# 2026-11-23 Caddy 共享配置覆盖调查

## 结论与证据

本站故障由一次远程 SSH 会话整份改写共享 Caddyfile 并重新加载引起。后台应用和数据库没有停止。整份配置被缩为仅含 另一应用 的94字节文件，本站 HTTPS 路由因此消失。

以下时间均为北京时间，来自服务器 systemd journal 的 sudo、SSH 和 Caddy 日志：

| 时间 | 已确认的操作或结果 |
|---|---|
| 15:00:27 | 远程会话执行 `sudo tail -n 30 /var/log/caddy/other-app-access.log` |
| 15:00:50 | 远程会话分析该日志中的 `/mcp`、`/api/`、`/auth/` 请求 |
| 15:01:29 | SSH 会话从 `[SSH client address redacted]` 登录 ubuntu，使用服务器登记为 `[approver account]` 的公钥 |
| 15:01:30 | 同一会话3088执行 `sudo tee /etc/caddy/Caddyfile`，文件被改写 |
| 15:01:30 | 执行 `sudo caddy validate --config /etc/caddy/Caddyfile` 和 `sudo systemctl reload caddy` |
| 15:01:30 | Caddy 日志确认重新加载后仅管理 `other-app.example.com` 的 TLS |
| 15:01:30 | 同一会话执行 `sudo rm -f /var/log/caddy/other-app-access.log` |
| 15:22:37 | 恢复本站站点配置及共享 import，HTTPS 恢复，选题池回查显示24条 |
| 15:29–15:30 | 上线配置保护并通过同类覆盖的线上回归演练 |

覆盖后的原文件保存在服务器 `/etc/caddy/Caddyfile.before-ai2993-repair-20261123T072237Z`。其中 另一应用 的访问日志配置为 `log { output discard }`。命令顺序和文件内容表明，这次变更与停用 另一应用 访问日志有关；这是基于证据的推断，不能还原当时的完整操作意图。sudo 日志没有保存 `tee` 的标准输入。

公钥指纹为 `[public-key fingerprint redacted]`。公钥标签只能说明使用了哪把凭据，不能证明是 部署维护者 本人操作，也不能确定具体智能体或聊天。未找到对应的服务器定时部署脚本或 cron；这次写入已明确关联到上述 SSH 会话。

## 为什么原来的检查没有拦住

共享主机被当成单个应用的主机来处理，修改 另一应用 的日志时重写了整个 Caddyfile，没有合并其他站点。原流程只执行 Caddy 自身的配置验证；合法的单站点配置也会通过验证，验证器并不知道另外一个业务域名必须保留。[Caddy 的配置验证说明](https://caddyserver.com/docs/command-line#caddy-validate)

此前仅把本站配置重新加入主文件，不能阻止下次整份覆盖。此次增加了独立的业务路由保护。

## 已部署的防护

- `/etc/caddy/Caddyfile` 只保留共享 import。本站与 另一应用 分别位于 `sites.d/agentic-ads.caddy`、`sites.d/other-app.caddy`，保留现有 另一应用 的日志设置。
- root拥有的 `/usr/local/sbin/caddy-safe-config` 在重新加载前验证 Caddy 配置，并核对两个域名的 HTTPS 路由及 `127.0.0.1:8093`、`127.0.0.1:8787` 上游。
- `caddy.service` 的 ExecReload 改为上述保护程序。缺少任意站点、端口错误或配置无效时，拒绝该次变更，恢复上一次成功加载的配置；错误配置不会被该入口加载。
- ExecStartPre 在服务启动前执行同类检查，必要时恢复配置，避免坏配置留到重启时生效。Caddy 主进程仍以 caddy 用户运行。
- `feedmob-caddy-guard.path` 监视共享主文件和两个站点文件，发现不经过正常部署入口的错误覆盖后自动恢复。正常编辑不会因文件变化被自动批准或加载。文件监视使用 [systemd.path](https://www.freedesktop.org/software/systemd/man/latest/systemd.path.html)。
- 最近一次成功配置和被拒绝的配置快照存于 `/var/lib/feedmob-caddy-guard`，目录700、快照600；保护日志进入 journal，不输出配置正文或密钥。

该防护针对误覆盖。持有 root/sudo 的维护者仍能主动停用保护或直接改 Caddy 管理接口；文件监视恢复也存在短暂延迟，不能承诺任何绕过方式都完全无中断。默认部署入口会在错误配置生效前拒绝它。

## 验证结果

1. 7项独立回归测试通过，覆盖漏站点、错误端口、仅HTTP、禁用自动证书、失败恢复、拒绝快照保留及不自动批准正常编辑。
2. 线上将磁盘文件暂时改成事故中的原始 另一应用-only 配置后执行 `systemctl reload caddy`：命令按预期失败，文件恢复，Caddy 进程及两个线上路由持续正常。
3. 以相同坏配置执行启动前检查：配置自动恢复；未重启线上 Caddy。
4. 绕过正常入口直接覆盖磁盘文件：文件监视自动恢复，拒绝事件及快照已记录。
5. 演练后本站 `/health` 返回200，另一应用 HTTPS 返回原有302，两个 systemd 单元处于正常运行/监视状态。应用及数据库未改动。

## 后续维护

修改对应的 `sites.d/*.caddy` 后运行 `sudo systemctl reload caddy`。不要整份覆盖主配置，不要直接使用 `caddy reload` 绕过正常入口。新增站点不应删除现有站点；有意更换现有域名或端口时，先同步修改保护程序的 `REQUIRED` 列表。

```sh
sudo /usr/local/sbin/caddy-safe-config check
sudo systemctl reload caddy
sudo systemctl status caddy feedmob-caddy-guard.path --no-pager
sudo journalctl -u caddy -u feedmob-caddy-guard.service --since '1 hour ago'
```

保护程序源码：`deploy/caddy_guard.py`；systemd文件：`deploy/caddy-guard.service.conf`、`deploy/feedmob-caddy-guard.service`、`deploy/feedmob-caddy-guard.path`。独立测试：`python3 -m unittest discover -s deploy/tests -v`，不需要数据库。

如需回滚保护本身：先停止并禁用 `feedmob-caddy-guard.path`，移走 `/etc/systemd/system/caddy.service.d/10-feedmob-config-guard.conf`，执行 daemon-reload，确认共享 import 与两个站点仍在，最后验证并重新加载 Caddy。无需停止应用或数据库；保留保护状态目录用于调查。
