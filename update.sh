#!/usr/bin/env bash
#
# update.sh — safe update / rollback for the Kompetenzen-Tool Docker stack.
# Run from the Komptenzen-Tool directory on Linux.
#
#   ./update.sh update                 Full guarded update (backup -> deploy -> verify,
#                                       auto code-rollback if verification fails).
#   ./update.sh backup                 Take a DB backup only (logical dump + volume snapshot).
#   ./update.sh rollback               Revert code to the last recorded commit (data untouched).
#   ./update.sh restore-data <file>    DESTRUCTIVE: replace the DB volume from a snapshot .tgz.
#
# Backups are written to ./backups/. This release has no schema migration, so a
# code rollback alone restores previous behaviour; the DB backup is insurance.

set -euo pipefail

BACKUP_DIR="./backups"
STAMP="$(date +%Y%m%d_%H%M%S)"
ROLLBACK_FILE="${BACKUP_DIR}/rollback_commit.txt"

# Files produced by the most recent backup in this run (for messages).
LAST_SQL=""
LAST_TGZ=""

log()  { printf '\033[1;34m[update]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[warn]\033[0m %s\n' "$*" >&2; }
err()  { printf '\033[1;31m[error]\033[0m %s\n' "$*" >&2; }
die()  { err "$*"; exit 1; }

# ---------------------------------------------------------------------------
# Environment / preconditions
# ---------------------------------------------------------------------------

# docker compose v2 ("docker compose") or v1 ("docker-compose")
if docker compose version >/dev/null 2>&1; then
  DC="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
  DC="docker-compose"
else
  die "Neither 'docker compose' nor 'docker-compose' found."
fi

require_tools() {
  for t in docker git curl tar; do
    command -v "$t" >/dev/null 2>&1 || die "Required tool not found: $t"
  done
}

require_root_dir() {
  [ -f docker-compose.yml ] || die "docker-compose.yml not found — run this from the Komptenzen-Tool directory."
  [ -f .env ]              || die ".env not found in the current directory."
}

load_env() {
  set -a; . ./.env; set +a
  : "${POSTGRES_USER:?POSTGRES_USER missing from .env}"
  : "${POSTGRES_PASSWORD:?POSTGRES_PASSWORD missing from .env}"
}

# Resolve the actual named volume backing the Postgres data dir.
pg_volume() {
  local cid vol="" proj
  cid="$($DC ps -aq db 2>/dev/null | head -n1 || true)"
  if [ -n "$cid" ]; then
    vol="$(docker inspect "$cid" \
      --format '{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql/data"}}{{.Name}}{{end}}{{end}}' \
      2>/dev/null || true)"
  fi
  if [ -z "$vol" ]; then
    proj="${COMPOSE_PROJECT_NAME:-$(basename "$PWD" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9_-' '_')}"
    vol="${proj}_pgdata"
  fi
  printf '%s' "$vol"
}

wait_db() {
  log "Waiting for PostgreSQL to be ready…"
  local i
  for i in $(seq 1 30); do
    if $DC exec -T db pg_isready -U "$POSTGRES_USER" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  die "PostgreSQL did not become ready."
}

# ---------------------------------------------------------------------------
# Backup
# ---------------------------------------------------------------------------

do_backup() {
  mkdir -p "$BACKUP_DIR"
  local vol; vol="$(pg_volume)"
  log "Postgres data volume: $vol"

  # 1) Portable logical dump (server-matched client — always works)
  log "Bringing db up for the logical dump…"
  $DC up -d db >/dev/null
  wait_db
  LAST_SQL="${BACKUP_DIR}/preupdate_${STAMP}.sql"
  log "Writing logical dump -> $LAST_SQL"
  $DC exec -T -e PGPASSWORD="$POSTGRES_PASSWORD" db \
    pg_dumpall -U "$POSTGRES_USER" > "$LAST_SQL"
  [ -s "$LAST_SQL" ] || die "Logical dump is empty — aborting."
  log "  logical dump size: $(du -h "$LAST_SQL" | cut -f1)"

  # 2) Exact physical snapshot (db stopped for a consistent copy)
  log "Stopping stack for a consistent volume snapshot…"
  $DC stop >/dev/null
  LAST_TGZ="${BACKUP_DIR}/pgdata_${STAMP}.tgz"
  log "Archiving volume $vol -> $LAST_TGZ"
  docker run --rm -v "${vol}:/data:ro" -v "$PWD/${BACKUP_DIR}:/backup" alpine \
    tar czf "/backup/pgdata_${STAMP}.tgz" -C /data .
  [ -s "$LAST_TGZ" ] || die "Volume snapshot is empty — aborting."
  log "  snapshot size: $(du -h "$LAST_TGZ" | cut -f1)"
}

# ---------------------------------------------------------------------------
# Verify
# ---------------------------------------------------------------------------

verify() {
  local port="${APP_PORT:-1337}" i
  log "Verifying health at http://localhost:${port}/api/health …"
  for i in $(seq 1 45); do
    if curl -fsS "http://localhost:${port}/api/health" >/dev/null 2>&1; then
      log "Health check OK."
      return 0
    fi
    sleep 2
  done
  err "Health check did not pass within ~90s."
  return 1
}

# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

cmd_backup() {
  require_tools; require_root_dir; load_env
  do_backup
  $DC up -d >/dev/null   # do_backup stops the stack
  log "✅ Backups written:"
  log "   $LAST_SQL"
  log "   $LAST_TGZ"
}

cmd_update() {
  require_tools; require_root_dir; load_env
  mkdir -p "$BACKUP_DIR"

  [ -z "$(git status --porcelain)" ] || die "Working tree is dirty. Commit/stash local changes first."

  local prev; prev="$(git rev-parse HEAD)"
  echo "$prev" > "$ROLLBACK_FILE"
  log "Recorded rollback commit: $prev"

  log "Maintenance mode: stopping frontend + backend…"
  $DC stop frontend backend >/dev/null

  do_backup   # leaves the whole stack stopped

  log "Fetching latest code…"
  if ! { git fetch origin && git checkout master && git pull --ff-only; }; then
    $DC start >/dev/null || true
    die "Could not fetch the new code. The previous version is running again."
  fi
  local new; new="$(git rev-parse HEAD)"
  log "Deploying $new (building images — may take several minutes)…"
  if $DC up -d --build && verify; then
    log "✅ Update to $new verified."
    log "Backups retained: $LAST_SQL , $LAST_TGZ"
    log "Tip: keep them for a week, then delete."
  else
    err "Verification FAILED — rolling back code to $prev (data is untouched)…"
    git checkout "$prev"
    $DC up -d --build
    if verify; then
      err "Code rolled back to $prev and healthy. Investigate before retrying."
      err "(You are on a detached checkout; run 'git checkout master' after the fix.)"
    else
      err "Rollback health check ALSO failed. If the database looks wrong, restore it:"
      err "   ./update.sh restore-data ${LAST_TGZ:-$BACKUP_DIR/pgdata_${STAMP}.tgz}"
    fi
    exit 1
  fi
}

cmd_rollback() {
  require_tools; require_root_dir
  [ -f "$ROLLBACK_FILE" ] || die "No recorded rollback commit ($ROLLBACK_FILE)."
  local prev; prev="$(cat "$ROLLBACK_FILE")"
  log "Rolling back code to $prev (data untouched)…"
  git checkout "$prev"
  $DC up -d --build
  if verify; then
    log "✅ Rolled back to $prev."
    log "(Detached checkout; run 'git checkout master' once you're ready to move forward again.)"
  else
    err "Health check failed after rollback — inspect: $DC ps ; $DC logs backend"
    exit 1
  fi
}

cmd_restore_data() {
  require_tools; require_root_dir; load_env
  local snap="${1:-}"
  [ -n "$snap" ] && [ -f "$snap" ] || die "Usage: $0 restore-data <backups/pgdata_TIMESTAMP.tgz>"
  local snapabs snapdir snapbase vol
  snapabs="$(readlink -f "$snap")"
  snapdir="$(dirname "$snapabs")"
  snapbase="$(basename "$snapabs")"
  vol="$(pg_volume)"

  echo
  warn "This DESTROYS the current database volume:"
  warn "    volume:   $vol"
  warn "    replace with: $snapabs"
  read -r -p "Type RESTORE (all caps) to proceed: " ans
  [ "$ans" = "RESTORE" ] || die "Aborted — nothing changed."

  log "Stopping and removing containers (volume preserved until wiped)…"
  $DC down
  log "Wiping and recreating volume $vol…"
  docker volume rm "$vol" >/dev/null 2>&1 || true
  docker volume create "$vol" >/dev/null
  log "Extracting snapshot into $vol…"
  docker run --rm -v "${vol}:/data" -v "${snapdir}:/backup:ro" alpine \
    tar xzf "/backup/${snapbase}" -C /data
  log "Starting stack…"
  $DC up -d
  if verify; then
    log "✅ Data restored from $snapbase and stack healthy."
  else
    err "Health check failed after restore — inspect: $DC ps ; $DC logs"
    exit 1
  fi
}

usage() {
  sed -n '3,13p' "$0"
}

main() {
  local cmd="${1:-}"; shift || true
  case "$cmd" in
    update)        cmd_update "$@" ;;
    backup)        cmd_backup "$@" ;;
    rollback)      cmd_rollback "$@" ;;
    restore-data)  cmd_restore_data "$@" ;;
    ""|-h|--help|help) usage ;;
    *) err "Unknown command: $cmd"; echo; usage; exit 2 ;;
  esac
}

main "$@"
