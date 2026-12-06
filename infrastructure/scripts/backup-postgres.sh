#!/usr/bin/env bash
# Write an encrypted PostgreSQL custom-format backup; caller provides libpq
# connection variables, PGPASSFILE and an age public recipient out of band.
set -euo pipefail
umask 077
: "${BACKUP_DIR:?Set BACKUP_DIR to a restricted, monitored destination}"
: "${BACKUP_RECIPIENT:?Set BACKUP_RECIPIENT to an age public key}"
: "${PGHOST:?Set PGHOST}"
: "${PGDATABASE:?Set PGDATABASE}"
: "${PGUSER:?Set PGUSER}"
command -v pg_dump >/dev/null || { echo 'pg_dump not found' >&2; exit 1; }
command -v age >/dev/null || { echo 'age not found' >&2; exit 1; }
if [[ -n "${PGPASSWORD:-}" ]]; then echo 'Use PGPASSFILE or another secure libpq mechanism instead of PGPASSWORD.' >&2; exit 1; fi
mkdir -p -- "$BACKUP_DIR"
tmp=$(mktemp "$BACKUP_DIR/.codezy-backup.XXXXXXXX")
trap 'rm -f -- "$tmp"' EXIT
# Pipefail is essential: a failed dump must not become an apparent backup.
pg_dump --format=custom --no-owner --no-privileges | age -r "$BACKUP_RECIPIENT" -o "$tmp"
test -s "$tmp" || { echo 'Encrypted backup is empty' >&2; exit 1; }
final="$BACKUP_DIR/codezy-$(date -u +%Y%m%dT%H%M%SZ)-$(basename "$tmp" | sed 's/.*\.//').dump.age"
mv -- "$tmp" "$final"
trap - EXIT
printf 'Encrypted backup created: %s\n' "$final"
