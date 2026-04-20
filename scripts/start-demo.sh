#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="${ROOT_DIR}/logs"

JAVA_PORT=8099
PYTHON_PORT=8000
MYSQL_PORT=13306
REDIS_PORT=16379
RABBITMQ_PORT=5672
PYTHON_BIN="${PYTHON_BIN:-/tmp/economic-venv/bin/python}"
BIG_MARKET_BASE_URL="${ECOM_BIG_MARKET_BASE_URL:-http://127.0.0.1:${JAVA_PORT}}"
CHECK_ONLY=0
OPEN_BROWSER=1

usage() {
  cat <<'USAGE'
用法: scripts/start-demo.sh [--check-only] [--no-open]

用途:
  一键体检并启动秋招演示环境：
  - Java big-market: http://127.0.0.1:8099
  - Python FastAPI: http://127.0.0.1:8000
  - Demo 页面: http://127.0.0.1:8000/demo

参数:
  --check-only   只做端口、文件和接口体检，不启动服务
  --no-open      启动后不自动打开浏览器
  -h, --help     显示帮助
USAGE
}

log() {
  printf '[demo] %s\n' "$1"
}

warn() {
  printf '[demo][提示] %s\n' "$1"
}

fail() {
  printf '[demo][失败] %s\n' "$1" >&2
  exit 1
}

check_command() {
  command -v "$1" >/dev/null 2>&1 || fail "缺少命令: $1"
}

check_port() {
  local port="$1"
  local name="${2:-port-${port}}"
  if nc -z 127.0.0.1 "$port" >/dev/null 2>&1; then
    log "${name} 端口 ${port} 已就绪"
    return 0
  fi
  warn "${name} 端口 ${port} 未监听"
  return 1
}

check_http() {
  local url="$1"
  curl -sS -m 5 "$url" >/dev/null
}

wait_http() {
  local url="$1"
  local name="$2"
  local attempt
  for attempt in $(seq 1 40); do
    if check_http "$url"; then
      log "${name} 已就绪: ${url}"
      return 0
    fi
    sleep 1
  done
  fail "${name} 启动超时: ${url}"
}

ensure_logs() {
  mkdir -p "$LOG_DIR"
}

check_files() {
  local jar="${ROOT_DIR}/big-market/big-market-app/target/big-market-app.jar"
  [[ -f "$jar" ]] || fail "缺少 Java jar: ${jar}。请先执行 big-market 打包。"
  [[ -x "$PYTHON_BIN" ]] || fail "缺少 Python 运行时: ${PYTHON_BIN}。可通过 PYTHON_BIN=/path/to/python 覆盖。"
  [[ -f "${ROOT_DIR}/python/main.py" ]] || fail "缺少 Python 入口: ${ROOT_DIR}/python/main.py"
}

check_infra_ports() {
  check_port "$MYSQL_PORT" "MySQL" || true
  check_port "$REDIS_PORT" "Redis" || true
  check_port "$RABBITMQ_PORT" "RabbitMQ" || true
}

start_java_if_needed() {
  if check_port "$JAVA_PORT" "Java big-market"; then
    return 0
  fi

  log "启动 Java big-market，日志: logs/demo-java.log"
  (
    cd "${ROOT_DIR}/big-market"
    java -Dspring.profiles.active=test -jar big-market-app/target/big-market-app.jar
  ) >"${LOG_DIR}/demo-java.log" 2>&1 &

  wait_http "http://127.0.0.1:${JAVA_PORT}/api/v1/raffle/erp/query_growth_scene?userId=xfg&channel=c01&source=s01" "Java 聚合快照接口"
}

start_python_if_needed() {
  if check_port "$PYTHON_PORT" "Python FastAPI"; then
    return 0
  fi

  log "启动 Python FastAPI，日志: logs/demo-python.log"
  (
    cd "${ROOT_DIR}/python"
    ECOM_BIG_MARKET_BASE_URL="$BIG_MARKET_BASE_URL" PYTHONPATH=. "$PYTHON_BIN" -m uvicorn main:app --host 127.0.0.1 --port ${PYTHON_PORT}
  ) >"${LOG_DIR}/demo-python.log" 2>&1 &

  wait_http "http://127.0.0.1:${PYTHON_PORT}/api/v1/demo/status" "Python Demo 状态接口"
}

verify_demo_endpoints() {
  log "验证 Demo 页面和企业面板数据源"
  curl -sS -m 5 "http://127.0.0.1:${PYTHON_PORT}/api/v1/demo/status" >/dev/null
  curl -sS -m 5 "http://127.0.0.1:${PYTHON_PORT}/demo" >/dev/null
  curl -sS -m 10 http://127.0.0.1:${PYTHON_PORT}/api/v1/metrics >/dev/null
  log "Demo 页面: http://127.0.0.1:${PYTHON_PORT}/demo"
}

open_demo() {
  if [[ "$OPEN_BROWSER" -eq 1 ]] && command -v open >/dev/null 2>&1; then
    open "http://127.0.0.1:${PYTHON_PORT}/demo"
  fi
}

for arg in "$@"; do
  case "$arg" in
    --check-only)
      CHECK_ONLY=1
      ;;
    --no-open)
      OPEN_BROWSER=0
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      usage
      fail "未知参数: ${arg}"
      ;;
  esac
done

check_command nc
check_command curl
check_files
ensure_logs
check_infra_ports

if [[ "$CHECK_ONLY" -eq 1 ]]; then
  check_port "$JAVA_PORT" "Java big-market" || true
  check_port "$PYTHON_PORT" "Python FastAPI" || true
  log "体检完成。若端口未就绪，可执行: scripts/start-demo.sh --no-open"
  exit 0
fi

start_java_if_needed
start_python_if_needed
verify_demo_endpoints
open_demo

log "演示环境已准备好。"
