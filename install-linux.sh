#!/usr/bin/env bash
# install-linux.sh
# Kompetenzen-Tool — Linux-Server / Ubuntu / Debian setup
# Usage:  bash install-linux.sh
#
# Tested on: Ubuntu 22.04 / 24.04, Debian 12
# Requires:  sudo privileges

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_PORT=1337
DB_PORT=5432

GREEN='\033[0;32m'; CYAN='\033[0;36m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
step()  { echo -e "\n${CYAN}==> $*${NC}"; }
ok()    { echo -e "    ${GREEN}[OK]${NC} $*"; }
warn()  { echo -e "    ${YELLOW}[!!]${NC} $*"; }
die()   { echo -e "    ${RED}[ERR]${NC} $*" >&2; exit 1; }

# ---------------------------------------------------------------------------
# 1. Root check
# ---------------------------------------------------------------------------
step "Berechtigungen pruefen"
if [[ $EUID -eq 0 ]]; then
    SUDO=""
    ok "Laeuft als root"
else
    SUDO="sudo"
    ok "Nutze sudo fuer privilegierte Befehle"
fi

# ---------------------------------------------------------------------------
# 2. Detect distro
# ---------------------------------------------------------------------------
step "Distribution erkennen"
if [[ -f /etc/os-release ]]; then
    . /etc/os-release
    DISTRO="${ID:-unknown}"
    ok "$PRETTY_NAME"
else
    die "Konnte /etc/os-release nicht lesen."
fi

case "$DISTRO" in
    ubuntu|debian|linuxmint|pop) PKG_MGR="apt-get" ;;
    fedora)                       PKG_MGR="dnf" ;;
    centos|rhel|rocky|almalinux) PKG_MGR="dnf" ;;
    arch|manjaro)                 PKG_MGR="pacman" ;;
    *)
        warn "Unbekannte Distribution '$DISTRO' – nehme apt-get an."
        PKG_MGR="apt-get"
        ;;
esac

# ---------------------------------------------------------------------------
# 3. System packages
# ---------------------------------------------------------------------------
step "Systempakete installieren"

if [[ "$PKG_MGR" == "apt-get" ]]; then
    $SUDO apt-get update -qq
    $SUDO apt-get install -y --no-install-recommends \
        ca-certificates curl gnupg lsb-release \
        git postgresql-client ufw openssl
    ok "Basispakete installiert"

elif [[ "$PKG_MGR" == "dnf" ]]; then
    $SUDO dnf install -y \
        ca-certificates curl gnupg git \
        postgresql ufw openssl
    ok "Basispakete installiert"

elif [[ "$PKG_MGR" == "pacman" ]]; then
    $SUDO pacman -Syu --noconfirm \
        curl gnupg git postgresql-libs ufw openssl
    ok "Basispakete installiert"
fi

# ---------------------------------------------------------------------------
# 4. Docker Engine
# ---------------------------------------------------------------------------
step "Docker Engine pruefen / installieren"

if command -v docker &>/dev/null; then
    ok "Docker bereits installiert: $(docker --version)"
else
    warn "Docker nicht gefunden – installiere Docker Engine..."

    if [[ "$PKG_MGR" == "apt-get" ]]; then
        $SUDO install -m 0755 -d /etc/apt/keyrings
        curl -fsSL https://download.docker.com/linux/${DISTRO}/gpg \
            | $SUDO gpg --dearmor -o /etc/apt/keyrings/docker.gpg
        $SUDO chmod a+r /etc/apt/keyrings/docker.gpg

        echo "deb [arch=$(dpkg --print-architecture) \
signed-by=/etc/apt/keyrings/docker.gpg] \
https://download.docker.com/linux/${DISTRO} \
$(lsb_release -cs) stable" \
            | $SUDO tee /etc/apt/sources.list.d/docker.list > /dev/null

        $SUDO apt-get update -qq
        $SUDO apt-get install -y docker-ce docker-ce-cli containerd.io \
            docker-buildx-plugin docker-compose-plugin

    elif [[ "$PKG_MGR" == "dnf" ]]; then
        $SUDO dnf config-manager --add-repo \
            https://download.docker.com/linux/centos/docker-ce.repo
        $SUDO dnf install -y docker-ce docker-ce-cli containerd.io \
            docker-buildx-plugin docker-compose-plugin

    elif [[ "$PKG_MGR" == "pacman" ]]; then
        $SUDO pacman -S --noconfirm docker docker-compose
    fi

    ok "Docker installiert: $(docker --version)"
fi

if ! docker compose version &>/dev/null; then
    die "Docker Compose nicht verfuegbar. Bitte manuell nachinstallieren."
fi
ok "Docker Compose: $(docker compose version --short)"

# ---------------------------------------------------------------------------
# 5. Add current user to docker group
# ---------------------------------------------------------------------------
step "Docker-Gruppe konfigurieren"
if [[ $EUID -ne 0 ]]; then
    if ! groups "$USER" | grep -q docker; then
        $SUDO usermod -aG docker "$USER"
        warn "Benutzer '$USER' zur Gruppe 'docker' hinzugefuegt."
        warn "Bitte neu einloggen oder 'newgrp docker' ausfuehren, dann Skript erneut starten."
        SUDO_DOCKER="sudo docker"
    else
        ok "Bereits in docker-Gruppe"
        SUDO_DOCKER="docker"
    fi
else
    SUDO_DOCKER="docker"
fi

# ---------------------------------------------------------------------------
# 6. Enable & start Docker service
# ---------------------------------------------------------------------------
step "Docker-Dienst starten"
if command -v systemctl &>/dev/null; then
    $SUDO systemctl enable docker
    $SUDO systemctl start docker
    ok "Docker-Dienst aktiv"
else
    warn "systemctl nicht gefunden – Docker manuell starten falls noetig."
fi

# ---------------------------------------------------------------------------
# 7. Create .env if missing
# ---------------------------------------------------------------------------
step "Konfiguration (.env)"
ENV_FILE="$REPO_DIR/.env"

if [[ ! -f "$ENV_FILE" ]]; then
    warn ".env nicht gefunden – wird angelegt"

    read -rp "    PostgreSQL-Benutzername [appuser]: " PG_USER
    PG_USER="${PG_USER:-appuser}"

    read -rsp "    PostgreSQL-Passwort: " PG_PASS; echo
    [[ -z "$PG_PASS" ]] && die "Passwort darf nicht leer sein."

    # Generate a random JWT secret; fall back to prompting if openssl not available
    JWT_SECRET_DEFAULT="$(openssl rand -hex 32 2>/dev/null || echo "")"
    if [[ -n "$JWT_SECRET_DEFAULT" ]]; then
        ok "JWT-Secret automatisch generiert"
        JWT_SECRET="$JWT_SECRET_DEFAULT"
    else
        read -rsp "    JWT-Secret (mind. 32 Zeichen): " JWT_SECRET; echo
        [[ ${#JWT_SECRET} -lt 32 ]] && die "JWT-Secret zu kurz (mind. 32 Zeichen)."
    fi

    read -rp "    App-Port [$APP_PORT]: " IN_APP_PORT
    APP_PORT="${IN_APP_PORT:-$APP_PORT}"

    read -rp "    DB-Port [$DB_PORT]: " IN_DB_PORT
    DB_PORT="${IN_DB_PORT:-$DB_PORT}"

    cat > "$ENV_FILE" <<EOF
POSTGRES_USER=${PG_USER}
POSTGRES_PASSWORD=${PG_PASS}
APP_PORT=${APP_PORT}
DB_PORT=${DB_PORT}
JWT_SECRET=${JWT_SECRET}
POSTGRES_URL=postgresql://${PG_USER}:${PG_PASS}@localhost:5432
EOF
    chmod 600 "$ENV_FILE"
    ok ".env erstellt (Berechtigungen: 600)"

    # A database volume from an earlier install still has its old password.
    # Removing it deletes ALL data, so ask first.
    if $SUDO_DOCKER volume ls --quiet | grep -q "pgdata"; then
        warn "Es gibt bereits ein Datenbankvolume. Mit neuen Zugangsdaten passt dessen Passwort nicht."
        warn "LOESCHEN entfernt das Volume samt ALLER Daten. Enter behaelt es."
        read -rp "    Zum Entfernen LOESCHEN eingeben: " WIPE
        if [[ "$WIPE" == "LOESCHEN" ]]; then
            $SUDO_DOCKER compose -f "$REPO_DIR/docker-compose.yml" down --volumes 2>/dev/null || true
            ok "Altes Datenbankvolume entfernt"
        else
            warn "Volume behalten: in .env das bisherige POSTGRES_PASSWORD eintragen."
        fi
    fi
else
    ok ".env bereits vorhanden"
    APP_PORT=$(grep "^APP_PORT=" "$ENV_FILE" | cut -d= -f2 | tr -d '[:space:]') || true
    APP_PORT="${APP_PORT:-1337}"
fi

# ---------------------------------------------------------------------------
# 8. Firewall (ufw)
# ---------------------------------------------------------------------------
step "Firewall – Port $APP_PORT"

if command -v ufw &>/dev/null; then
    UFW_STATUS=$($SUDO ufw status | head -1)
    if echo "$UFW_STATUS" | grep -q "active"; then
        $SUDO ufw allow "$APP_PORT"/tcp comment "Kompetenzen-Tool" 2>/dev/null || true
        ok "UFW: Port $APP_PORT freigegeben"
    else
        warn "UFW ist inaktiv – Port wird nicht geblockt, aber auch nicht explizit freigegeben."
        warn "Aktivieren mit: sudo ufw enable"
    fi
else
    warn "ufw nicht gefunden – Firewall manuell konfigurieren (Port $APP_PORT/tcp)."
fi

# ---------------------------------------------------------------------------
# 9. SSL-Zertifikat (selbstsigniert)
# ---------------------------------------------------------------------------
step "SSL-Zertifikat pruefen"
SSL_DIR="$REPO_DIR/ssl"
mkdir -p "$SSL_DIR"
if [[ ! -f "$SSL_DIR/cert.pem" || ! -f "$SSL_DIR/key.pem" ]]; then
    openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
        -keyout "$SSL_DIR/key.pem" \
        -out    "$SSL_DIR/cert.pem" \
        -subj   "/CN=kompetenzen-tool" \
        2>/dev/null
    chmod 600 "$SSL_DIR/key.pem"
    ok "Selbstsigniertes Zertifikat erstellt (gueltig 10 Jahre)"
else
    ok "SSL-Zertifikat bereits vorhanden"
fi

# ---------------------------------------------------------------------------
# 10. Required directories
# ---------------------------------------------------------------------------
step "Verzeichnisse pruefen"
for dir in data app/TexTemplate zeugnisse; do
    full="$REPO_DIR/$dir"
    if [[ ! -d "$full" ]]; then
        mkdir -p "$full"
        ok "Erstellt: $dir"
    else
        ok "Vorhanden: $dir"
    fi
done
# zeugnisse is bind-mounted into the Docker container and must be writable
# by the container's appuser (UID 1000 from useradd -m appuser in the Dockerfile).
$SUDO chown 1000:1000 "$REPO_DIR/zeugnisse"
ok "Eigentuemer gesetzt: zeugnisse → UID 1000 (Docker appuser)"
# same for the automatic database backups
mkdir -p "$REPO_DIR/dumps"
$SUDO chown -R 1000:1000 "$REPO_DIR/dumps"
ok "Eigentuemer gesetzt: dumps → UID 1000"

# ---------------------------------------------------------------------------
# 11. Benutzerkonten konfigurieren (VOR dem Build)
# ---------------------------------------------------------------------------
step "Admin-Konto konfigurieren"
read -rp "    Admin-Benutzername [admin]: " ADMIN_USER
ADMIN_USER="${ADMIN_USER:-admin}"
while true; do
    read -rsp "    Admin-Passwort (mind. 8 Zeichen): " ADMIN_PASS; echo
    [[ ${#ADMIN_PASS} -ge 8 ]] && break
    warn "Passwort zu kurz, bitte erneut eingeben."
done
ok "Admin-Konto vorgemerkt: $ADMIN_USER"

step "Lehrer-Konto konfigurieren"
read -rp "    Lehrer-Benutzername [lehrer]: " LEHRER_USER
LEHRER_USER="${LEHRER_USER:-lehrer}"
while true; do
    read -rsp "    Lehrer-Passwort (mind. 6 Zeichen): " LEHRER_PASS; echo
    [[ ${#LEHRER_PASS} -ge 6 ]] && break
    warn "Passwort zu kurz, bitte erneut eingeben."
done
# Confirm lehrer password
while true; do
    read -rsp "    Lehrer-Passwort bestaetigen: " LEHRER_PASS2; echo
    [[ "$LEHRER_PASS" == "$LEHRER_PASS2" ]] && break
    warn "Passwoerter stimmen nicht ueberein, bitte erneut."
    read -rsp "    Lehrer-Passwort (mind. 6 Zeichen): " LEHRER_PASS; echo
done
ok "Lehrer-Konto vorgemerkt: $LEHRER_USER"

# ---------------------------------------------------------------------------
# 12. Build & start
# ---------------------------------------------------------------------------
step "Docker-Container bauen und starten"
cd "$REPO_DIR"
$SUDO_DOCKER compose up --build -d
ok "Container gestartet"

# ---------------------------------------------------------------------------
# 13. Warte auf Backend, lege Konten an
# ---------------------------------------------------------------------------

# Helper: create a user directly via docker exec (no HTTP access needed)
_create_user() {
    local uname="$1" upass="$2" urole="$3"
    local tmpfile
    tmpfile="$(mktemp /tmp/kt_create_user_XXXXXX.py)"
    cat > "$tmpfile" <<'PYEOF'
import os, auth_pure
from sqlalchemy.exc import IntegrityError
try:
    auth_pure.create_user(os.environ['KT_U'], os.environ['KT_P'], role=os.environ['KT_R'])
    print('created')
except IntegrityError:
    print('exists')
PYEOF
    local result
    result=$(KT_U="$uname" KT_P="$upass" KT_R="$urole" \
        $SUDO_DOCKER compose exec -T backend python < "$tmpfile" 2>/dev/null || echo "error")
    rm -f "$tmpfile"
    echo "$result"
}

step "Warte auf Backend"
BACKEND_READY=0
printf "    "
for i in $(seq 1 60); do
    if $SUDO_DOCKER compose logs backend 2>&1 | grep -q "Application startup complete"; then
        BACKEND_READY=1
        break
    fi
    sleep 3
    printf "."
done
echo ""

if [[ $BACKEND_READY -eq 0 ]]; then
    warn "Timeout – versuche Konto-Erstellung trotzdem..."
else
    ok "Backend bereit"
fi

step "Konten anlegen"
R_ADMIN=$(_create_user "$ADMIN_USER" "$ADMIN_PASS" "admin")
case "$R_ADMIN" in
    *created*) ok "Admin-Konto '$ADMIN_USER' angelegt" ;;
    *exists*)  ok "Admin-Konto '$ADMIN_USER' bereits vorhanden" ;;
    *)         warn "Fehler beim Anlegen des Admin-Kontos: $R_ADMIN" ;;
esac

R_LEHRER=$(_create_user "$LEHRER_USER" "$LEHRER_PASS" "lehrer")
case "$R_LEHRER" in
    *created*) ok "Lehrer-Konto '$LEHRER_USER' angelegt" ;;
    *exists*)  ok "Lehrer-Konto '$LEHRER_USER' bereits vorhanden" ;;
    *)         warn "Fehler beim Anlegen des Lehrer-Kontos: $R_LEHRER" ;;
esac

# ---------------------------------------------------------------------------
# 14. Access info
# ---------------------------------------------------------------------------
step "Fertig!"

LAN_IP=$(hostname -I 2>/dev/null | awk '{print $1}') || LAN_IP=""

echo ""
echo -e "  ${GREEN}App:      ${NC}https://localhost:${APP_PORT}"
if [[ -n "$LAN_IP" ]]; then
    echo -e "  ${GREEN}Netzwerk: ${NC}https://${LAN_IP}:${APP_PORT}"
fi
echo -e "  ${YELLOW}Hinweis:  ${NC}Zertifikat ist selbstsigniert – Browser-Warnung einmalig bestaetigen."
echo ""
echo -e "  ${NC}Logs:       docker compose logs -f"
echo -e "  ${NC}Stoppen:    docker compose down"
echo -e "  ${NC}Neu bauen:  docker compose up --build -d"
echo ""
