# Shared Caddy host: intake-host.example.com

This host serves multiple applications. Do not replace `/etc/caddy/Caddyfile` with a single application's configuration, including when changing logging settings.

Keep `import /etc/caddy/sites.d/*.caddy` in the main Caddyfile. Change only the corresponding file:

- `sites.d/agentic-ads.caddy`: agentic-ads.techmob.net → 127.0.0.1:8093
- `sites.d/other-app.caddy`: other-app.example.com → 127.0.0.1:8787

Before the first reload with access logging enabled, create the site's log as the `caddy` user with mode `0600`.

```sh
sudo -u caddy sh -c 'umask 077; touch /var/log/caddy/agentic-ads-access.log'
```

Use `sudo systemctl reload caddy`. Its guard checks both required HTTPS routes and upstreams, saves successful configurations, and rejects/restores accidental overwrites. Direct `caddy reload` or admin API writes bypass this pre-load check and must not be used for normal deployment.

`feedmob-caddy-guard.path` also detects invalid file changes and restores the last successful configuration. Valid file edits are not automatically applied. See `journalctl -u caddy -u feedmob-caddy-guard.service` for rejected changes; private snapshots live in `/var/lib/feedmob-caddy-guard`.

Before an intentional domain/port migration, update `REQUIRED` in `/usr/local/sbin/caddy-safe-config` and its source in `/srv/feedmob-intake/current/deploy/caddy_guard.py`. Do not disable the guard merely to make an incomplete configuration load.

This rule was added after a 另一应用-only Caddyfile overwrite on 2026-11-23 removed the agentic-ads HTTPS route. The investigation is in `/srv/feedmob-intake/current/docs/CADDY-INCIDENT-20261123.md`.
