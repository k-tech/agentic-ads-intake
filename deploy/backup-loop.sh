#!/bin/sh
set -eu
umask 077
mkdir -p /backups
while true; do
  today=$(date +%F)
  target="/backups/intake-${today}.dump"
  if [ ! -f "$target" ]; then
    if pg_dump -Fc > "${target}.partial"; then
      pg_restore --list "${target}.partial" >/dev/null
      mv "${target}.partial" "$target"
      find /backups -name 'intake-*.dump' -mtime +13 -delete
      date -Iseconds > /backups/last-success.txt
    else
      rm -f "${target}.partial"
      echo 'Backup failed; will retry in one hour' >&2
    fi
  fi
  sleep 3600
done
