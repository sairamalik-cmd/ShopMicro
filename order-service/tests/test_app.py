import pytest
from unittest.mock import MagicMock, patch
import app as svc

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(svc, "ensure_table", lambda: None)
    return svc.app.test_client()

def fake_conn():
    conn, cur = MagicMock(), MagicMock()
    conn.cursor.return_value = cur
    cur.lastrowid = 7
    return conn

def test_health(client):
    assert client.get("/health").status_code == 200

def test_create_order_ok(client):
    prod = MagicMock(status_code=200); prod.json.return_value = {"id": 1, "price": 10.0}
    with patch.object(svc.requests, "get", return_value=prod), \
         patch.object(svc, "get_conn", return_value=fake_conn()):
        r = client.post("/orders", json={"product_id": 1, "quantity": 3})
    assert r.status_code == 201 and r.json["total"] == 30.0

def test_order_unknown_product(client):
    with patch.object(svc.requests, "get", return_value=MagicMock(status_code=404)):
        assert client.post("/orders", json={"product_id": 99, "quantity": 1}).status_code == 404

def test_order_invalid_input(client):
    assert client.post("/orders", json={"product_id": "x"}).status_code == 400
