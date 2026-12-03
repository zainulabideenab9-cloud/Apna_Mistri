"""HTTP bridge integration tests using the real dispatcher and a temporary DB."""
from __future__ import annotations

import json
import shutil
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from app import config
from app.database.connection import initialize_schema
from app.database.seed_db import seed_database
from app.http_bridge import create_server
from app.protocol.dispatcher import Dispatcher


@pytest.fixture
def bridge(tmp_path, monkeypatch):
    server_root = Path(__file__).resolve().parents[1]
    source_seed = server_root / "data" / "seed"
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(source_seed / filename, seed_dir / filename)

    db_path = tmp_path / "bridge.sqlite3"
    initialize_schema(db_path)
    seed_database(db_path, seed_dir)
    monkeypatch.setattr(config, "DB_PATH", db_path)

    dispatcher = Dispatcher()
    httpd = create_server(dispatcher, host="127.0.0.1", port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        yield base_url
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)


def post_json(base_url: str, body: bytes) -> tuple[int, dict]:
    request = urllib.request.Request(
        f"{base_url}/api",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read().decode("utf-8"))


def test_ping_returns_dispatcher_success(bridge):
    status, response = post_json(
        bridge,
        json.dumps({
            "request_id": "bridge-ping-1",
            "action": "system.ping",
            "payload": {},
        }).encode("utf-8"),
    )
    assert status == 200
    assert response == {
        "request_id": "bridge-ping-1",
        "success": True,
        "data": {"status": "ok"},
        "error": None,
    }


def test_admin_summary_without_token_is_rejected(bridge):
    status, response = post_json(
        bridge,
        json.dumps({
            "request_id": "admin-no-token",
            "action": "admin.dashboard.summary",
            "payload": {},
        }).encode("utf-8"),
    )
    assert status == 200
    assert response["success"] is False
    assert response["error"]["code"] == "AUTHENTICATION_REQUIRED"


def test_invalid_json_returns_invalid_json(bridge):
    status, response = post_json(bridge, b'{"request_id":')
    assert status == 400
    assert response["success"] is False
    assert response["error"]["code"] == "INVALID_JSON"


def test_root_serves_apna_mistri_dashboard(bridge):
    with urllib.request.urlopen(f"{bridge}/", timeout=3) as response:
        body = response.read().decode("utf-8")
        assert response.status == 200
        assert "Apna Mistri" in body
