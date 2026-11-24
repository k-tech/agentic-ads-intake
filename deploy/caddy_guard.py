#!/usr/bin/python3
"""Keep shared-host routes present before Caddy accepts configuration changes."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

REQUIRED = {
    "agentic-ads.techmob.net": "127.0.0.1:8093",
    "other-app.example.com": "127.0.0.1:8787",
}


class Rejected(Exception):
    pass


def check_routes(config):
    """Require a host-specific HTTPS route to each existing application's port."""
    found = set()
    servers = config.get("apps", {}).get("http", {}).get("servers", {})
    for server in servers.values():
        if ":443" not in server.get("listen", []):
            continue
        if any(server.get("automatic_https", {}).get(k) for k in ("disable", "disable_certificates")):
            continue
        for route in server.get("routes", []):
            hosts = set()
            for matcher in route.get("match", []):
                if set(matcher) == {"host"}:
                    hosts.update(matcher["host"])
            upstreams = set()

            def walk(node):
                if isinstance(node, dict):
                    if node.get("handler") == "reverse_proxy":
                        upstreams.update(u.get("dial") for u in node.get("upstreams", []))
                    for value in node.values():
                        walk(value)
                elif isinstance(node, list):
                    for value in node:
                        walk(value)

            walk(route.get("handle", []))
            found.update(host for host in hosts & REQUIRED.keys() if upstreams == {REQUIRED[host]})
    missing = REQUIRED.keys() - found
    if missing:
        raise Rejected("missing HTTPS host/upstream: " + ", ".join(sorted(missing)))


def atomic_write(path, text, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".guard-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(name, mode)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


class Guard:
    def __init__(self, config_dir=Path("/etc/caddy"), state_dir=Path("/var/lib/feedmob-caddy-guard")):
        self.config_dir = config_dir
        self.state_dir = state_dir
        self.good = state_dir / "last-good.json"

    def files(self):
        paths = [self.config_dir / "Caddyfile", *sorted((self.config_dir / "sites.d").glob("*.caddy"))]
        result = {}
        for path in paths:
            if path.is_symlink():
                raise Rejected("symlink configuration is unsupported")
            if path.exists():
                result[str(path.relative_to(self.config_dir))] = path.read_text()
        return result

    def candidate(self):
        before = self.files()
        try:
            adapted = subprocess.run(
                ["/usr/sbin/runuser", "-u", "caddy", "--", "/usr/bin/caddy", "adapt",
                 "--config", str(self.config_dir / "Caddyfile"), "--adapter", "caddyfile", "--validate"],
                capture_output=True, text=True, timeout=20,
            )
        except subprocess.TimeoutExpired as exc:
            raise Rejected("Caddy validation timed out") from exc
        if adapted.returncode:
            raise Rejected("Caddy validation failed; configuration details are not logged")
        try:
            config = json.loads(adapted.stdout)
        except ValueError as exc:
            raise Rejected("invalid adapted JSON") from exc
        check_routes(config)
        if self.files() != before:
            raise Rejected("configuration changed during validation")
        return {"files": before, "config": config}

    def apply(self, bundle):
        # Load the exact validated JSON, rather than rereading a file another deployer can change.
        atomic_write(self.state_dir / "loading.json", json.dumps(bundle["config"]))
        command = subprocess.run(
            ["/usr/bin/caddy", "reload", "--config", str(self.state_dir / "loading.json"), "--force"],
            capture_output=True, text=True, timeout=25,
        )
        if command.returncode:
            raise Rejected("Caddy reload failed; last approved configuration is retained")

    def restore(self, reason):
        if not self.good.exists():
            raise Rejected("no last-good configuration; refusing automatic recovery")
        bundle = json.loads(self.good.read_text())
        check_routes(bundle["config"])
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
        try:
            rejected = self.files()
        except Rejected:
            rejected = {}
        atomic_write(self.state_dir / ("rejected-" + stamp + ".json"), json.dumps({"reason": reason, "files": rejected}))
        for path in (self.config_dir / "sites.d").glob("*.caddy"):
            if str(path.relative_to(self.config_dir)) not in bundle["files"]:
                path.rename(path.with_name(path.name + ".rejected-" + stamp))
        for name, text in bundle["files"].items():
            if name != "Caddyfile" and not (name.startswith("sites.d/") and Path(name).name == name.removeprefix("sites.d/")):
                raise Rejected("invalid path in last-good snapshot")
            atomic_write(self.config_dir / name, text, 0o644)
        print("caddy-guard: REJECTED " + reason + "; restored last-good configuration", flush=True)
        return bundle

    def run(self, mode):
        try:
            candidate = self.candidate()
        except Rejected as exc:
            if mode == "check":
                raise
            restored = self.restore(str(exc))
            self.candidate()  # Check restored files before startup or a live reload.
            if mode != "preflight":
                self.apply(restored)
            return 1 if mode == "reload" else 0
        if mode == "reload":
            try:
                self.apply(candidate)
            except (Rejected, subprocess.TimeoutExpired) as exc:
                restored = self.restore(str(exc))
                self.apply(restored)
                return 1
            atomic_write(self.good, json.dumps(candidate))
            digest = hashlib.sha256(json.dumps(candidate["files"], sort_keys=True).encode()).hexdigest()[:16]
            print("caddy-guard: accepted configuration " + digest, flush=True)
        # Watch events do not apply/approve edits that have not passed an explicit reload.
        return 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in {"check", "reload", "preflight", "watch"}:
        sys.exit("usage: caddy-safe-config {check|reload|preflight|watch}")
    if os.geteuid() != 0:
        sys.exit("caddy-safe-config must run as root")
    guard = Guard()
    guard.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(guard.state_dir, 0o700)
    try:
        with open("/run/lock/feedmob-caddy-guard.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            sys.exit(guard.run(sys.argv[1]))
    except (Rejected, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print("caddy-guard: ERROR " + str(exc), file=sys.stderr)
        sys.exit(1)
