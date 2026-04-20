from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
SCRIPT_PATH = ROOT_DIR / "scripts" / "start-demo.sh"


def test_demo_start_script_documents_check_only_and_ports():
    script = SCRIPT_PATH.read_text(encoding="utf-8")

    assert "用法:" in script
    assert "--check-only" in script
    assert "JAVA_PORT=8099" in script
    assert "PYTHON_PORT=8000" in script
    assert "ECOM_BIG_MARKET_BASE_URL" in script
    assert "http://127.0.0.1:${PYTHON_PORT}/demo" in script


def test_demo_start_script_starts_java_and_python_safely():
    script = SCRIPT_PATH.read_text(encoding="utf-8")

    assert "-Dspring.profiles.active=test" in script
    assert "big-market-app/target/big-market-app.jar" in script
    assert "uvicorn main:app --host 127.0.0.1 --port ${PYTHON_PORT}" in script
    assert "logs/demo-java.log" in script
    assert "logs/demo-python.log" in script
    assert "kill -9" not in script
    assert "rm -rf" not in script


def test_demo_start_script_has_readiness_checks():
    script = SCRIPT_PATH.read_text(encoding="utf-8")

    assert "MYSQL_PORT=13306" in script
    assert "REDIS_PORT=16379" in script
    assert "RABBITMQ_PORT=5672" in script
    assert 'check_port "$MYSQL_PORT"' in script
    assert 'check_port "$REDIS_PORT"' in script
    assert 'check_port "$RABBITMQ_PORT"' in script
    assert "wait_http \"http://127.0.0.1:${PYTHON_PORT}/api/v1/demo/status\"" in script
    assert "curl -sS -m 10 http://127.0.0.1:${PYTHON_PORT}/api/v1/metrics" in script
