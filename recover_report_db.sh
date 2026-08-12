#!/usr/bin/env bash
# recover_report_db.sh — replace a report DB's contents with another database's.
# One-off recovery for teacher data that leaked into the 'postgres' maintenance DB.
# Run from the Komptenzen-Tool directory. DESTRUCTIVE: drops & recreates <target>.
#
#   ./recover_report_db.sh <target_report_db> [source_db=postgres]
#
# Safety: dumps the source AND the current target into ./backups/ first, and
# asks you to type the target name to confirm. The auth table (admin_users) is
# never copied into the report DB.
set -euo pipefail

TARGET="${1:-}"
SOURCE="${2:-postgres}"
BACKUP_DIR="./backups"
STAMP="$(date +%Y%m%d_%H%M%S)"

[ -n "$TARGET" ] || { echo "Usage: $0 <target_report_db> [source_db=postgres]"; exit 2; }
[ -f docker-compose.yml ] && [ -f .env ] || { echo "Run from the Komptenzen-Tool directory."; exit 1; }
set -a; . ./.env; set +a
if docker compose version >/dev/null 2>&1; then DC="docker compose"; else DC="docker-compose"; fi

PSQL() { $DC exec -T -e PGPASSWORD="$POSTGRES_PASSWORD" db psql -U "$POSTGRES_USER" "$@"; }
DUMP() { $DC exec -T -e PGPASSWORD="$POSTGRES_PASSWORD" db pg_dump -U "$POSTGRES_USER" "$@"; }

src_n=$(PSQL -d "$SOURCE" -tAc "SELECT count(*) FROM students" 2>/dev/null | tr -d '[:space:]' || echo "?")
echo
echo "  SOURCE (read-only): $SOURCE   (${src_n} students)"
echo "  TARGET (WILL BE WIPED and replaced): $TARGET"
echo
read -r -p "Type the target name to confirm overwrite: " ans
[ "$ans" = "$TARGET" ] || { echo "Aborted — nothing changed."; exit 1; }

mkdir -p "$BACKUP_DIR"
echo "Saving safety dumps to $BACKUP_DIR/ …"
DUMP -d "$TARGET" > "$BACKUP_DIR/${TARGET}_pre_${STAMP}.sql" 2>/dev/null || echo "  (current target dump skipped)"
DUMP --no-owner --no-privileges --exclude-table=admin_users -d "$SOURCE" \
     > "$BACKUP_DIR/${SOURCE}_report_${STAMP}.sql"
[ -s "$BACKUP_DIR/${SOURCE}_report_${STAMP}.sql" ] || { echo "Source dump empty — abort."; exit 1; }
echo "  source dump: $(du -h "$BACKUP_DIR/${SOURCE}_report_${STAMP}.sql" | cut -f1)"

echo "Stopping backend + frontend …"
$DC stop frontend backend >/dev/null

echo "Recreating $TARGET …"
PSQL -d postgres -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='${TARGET}' AND pid<>pg_backend_pid();" >/dev/null
PSQL -d postgres -c "DROP DATABASE IF EXISTS \"${TARGET}\";" >/dev/null
PSQL -d postgres -c "CREATE DATABASE \"${TARGET}\";" >/dev/null

echo "Loading $SOURCE → $TARGET …"
PSQL -q -v ON_ERROR_STOP=1 -d "$TARGET" < "$BACKUP_DIR/${SOURCE}_report_${STAMP}.sql" >/dev/null

echo "Restarting app …"
$DC up -d >/dev/null

echo "----- verification -----"
PSQL -d "$SOURCE" -tAc "SELECT 'source: '||(SELECT count(*) FROM students)||' students / '||(SELECT count(*) FROM grades)||' grades'"
PSQL -d "$TARGET" -tAc "SELECT 'target: '||(SELECT count(*) FROM students)||' students / '||(SELECT count(*) FROM grades)||' grades'"
echo
echo "Done. Safety dumps kept: ${BACKUP_DIR}/${SOURCE}_report_${STAMP}.sql , ${BACKUP_DIR}/${TARGET}_pre_${STAMP}.sql"
echo "Full rollback if needed: ./update.sh restore-data backups/pgdata_<stamp>.tgz"
