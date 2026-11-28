#!/usr/bin/env bash
# NagarSeva: start the whole project with one command.
#
#   ./start_project.sh            start everything (database, photo storage, app) and print the links
#   ./start_project.sh --apk      also build the Android app (APK) for phones on this Wi-Fi
#   ./start_project.sh --test     run the backend tests (separate throwaway database)
#   ./start_project.sh --logs     follow the app logs
#   ./start_project.sh --stop     stop everything (data is kept)
#
# Needs only Docker (Docker Desktop on Mac/Windows, Docker Engine + Compose on Linux).
set -euo pipefail
cd "$(dirname "$0")"

GREEN=$'\033[32m'; YELLOW=$'\033[33m'; RED=$'\033[31m'; BOLD=$'\033[1m'; RESET=$'\033[0m'
say()  { printf '%s\n' "${GREEN}==>${RESET} $*"; }
warn() { printf '%s\n' "${YELLOW}!!${RESET} $*"; }
die()  { printf '%s\n' "${RED}xx${RESET} $*" >&2; exit 1; }

# ---------------------------------------------------------------- Docker
need_docker() {
  command -v docker >/dev/null 2>&1 || die "Docker is not installed. Get Docker Desktop: https://www.docker.com/products/docker-desktop/"
  docker compose version >/dev/null 2>&1 || die "Docker Compose v2 is missing (the 'docker compose' command)."
  if ! docker info >/dev/null 2>&1; then
    if [[ "$(uname)" == "Darwin" ]]; then
      say "Starting Docker Desktop..."
      open -a Docker || true
    else
      warn "Docker is not running. Start it (e.g. 'sudo systemctl start docker')."
    fi
    for _ in $(seq 1 60); do docker info >/dev/null 2>&1 && break; sleep 2; done
    docker info >/dev/null 2>&1 || die "Docker did not start. Open Docker and run this script again."
  fi
}

lan_ip() {
  local ip=""
  if [[ "$(uname)" == "Darwin" ]]; then
    ip=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || true)
  else
    ip=$(hostname -I 2>/dev/null | awk '{print $1}' || true)
  fi
  echo "${ip:-localhost}"
}

rand() { LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c "${1:-32}"; }

# ---------------------------------------------------------------- .env (created once, never committed)
make_env() {
  [[ -f .env ]] && return
  say "First run: creating .env with fresh random secrets"
  cp .env.example .env
  set_env APP_SECRET "$(rand 48)"
  set_env S3_SECRET_KEY "$(rand 32)"
  set_env DB_PASSWORD "$(rand 24)"
  set_env DEMO_STAFF_PASSWORD "Demo@$(rand 6)"
  if [[ -t 0 ]]; then
    printf 'Groq API key for the AI (Enter to skip; get one at https://console.groq.com/keys): '
    read -r key || key=""
    [[ -n "$key" ]] && set_env GROQ_API_KEY "$key"
  fi
  grep -q '^GROQ_API_KEY=.\+' .env || warn "No GROQ_API_KEY: complaints go to the Triage Desk (keyword fallback). Add it to .env later."
}

set_env() {  # set_env KEY VALUE  (replace the line, or add it)
  local k="$1" v="$2"
  if grep -q "^${k}=" .env; then
    awk -v k="$k" -v v="$v" 'BEGIN{FS=OFS="="} $1==k{$0=k"="v} {print}' .env > .env.tmp && mv .env.tmp .env
  else
    printf '%s=%s\n' "$k" "$v" >> .env
  fi
}

env_val() { grep -E "^$1=" .env | tail -1 | cut -d= -f2-; }

# ---------------------------------------------------------------- actions
start() {
  need_docker
  make_env
  mkdir -p images secrets
  say "Building and starting: database, photo storage (MinIO), app"
  docker compose up -d --build
  say "Waiting for the app to be ready..."
  for _ in $(seq 1 90); do
    curl -fs http://localhost:8000/api/health >/dev/null 2>&1 && break
    sleep 2
  done
  curl -fs http://localhost:8000/api/health >/dev/null 2>&1 || die "The app did not start. See: ./start_project.sh --logs"

  local ip; ip=$(lan_ip)
  local pw; pw=$(env_val DEMO_STAFF_PASSWORD)
  cat <<EOF

${BOLD}NagarSeva is running${RESET}

  Citizen portal      http://localhost:8000          (phones on this Wi-Fi: http://${ip}:8000)
  Staff login         http://localhost:8000/staff
  Central dashboard   http://localhost:8000/central
  API docs            http://localhost:8000/docs
  Photo storage       http://127.0.0.1:9001          (MinIO console, login: S3_ACCESS_KEY / S3_SECRET_KEY in .env)

  Demo staff accounts (password: DEMO_STAFF_PASSWORD in .env${pw:+, currently "$pw"})
    roads.admin  sanitation.admin  drainage.admin  electrical.admin  water.admin
    roads.worker1 ... water.worker2   triage.officer   central.admin

  Android app         releases/NagarSeva.apk  (build a fresh one for this Wi-Fi: ./start_project.sh --apk)
  Stop                ./start_project.sh --stop       Logs: ./start_project.sh --logs

EOF
}

build_apk() {
  need_docker
  local ip; ip=$(lan_ip)
  say "Building the Android app for server http://${ip}:8000 (first build can take 30-50 minutes; later ones are faster)"
  if [[ -f mobile/push.json ]]; then
    # Firebase settings for push notifications (see mobile/README.md), with this computer's address.
    sed -E "s#\"API_BASE\": *\"[^\"]*\"#\"API_BASE\": \"http://${ip}:8000\"#" mobile/push.json > mobile/build-defines.json
    say "Push notifications: on (mobile/push.json found)"
    ./mobile/flutter.sh build apk --release --dart-define-from-file=build-defines.json
    rm -f mobile/build-defines.json
  else
    warn "Push notifications: off (no mobile/push.json; see mobile/README.md)"
    ./mobile/flutter.sh build apk --release --dart-define=API_BASE="http://${ip}:8000"
  fi
  mkdir -p releases
  cp mobile/build/app/outputs/flutter-apk/app-release.apk releases/NagarSeva.apk
  say "APK ready: releases/NagarSeva.apk"
  echo "   Copy it to an Android phone on the same Wi-Fi and open it (allow 'install unknown apps')."
  echo "   The server address can also be changed inside the app: Settings > Server address."
}

run_tests() {
  need_docker
  say "Backend tests (throwaway database)"
  docker compose -f docker-compose.test.yml run --rm tests
  docker compose -f docker-compose.test.yml down -v >/dev/null 2>&1 || true
  say "Mobile app tests"
  ./mobile/flutter.sh test
}

case "${1:-}" in
  ""|--start) start ;;
  --apk)      start; build_apk ;;
  --test)     run_tests ;;
  --logs)     docker compose logs -f api ;;
  --stop)     docker compose down; say "Stopped. Data is kept (database volume and ./images)." ;;
  -h|--help)  sed -n '2,10p' "$0" ;;
  *)          die "Unknown option '$1'. Try --help." ;;
esac
