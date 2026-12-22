import pytest
from unittest.mock import MagicMock, patch
import app as svc

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(svc, "ensure_table", lambda: None)
    return svc.app.test_client()

def fake_conn(rows=None, one=None, lastrowid=5):
    conn, cur = MagicMock(), MagicMock()
    conn.cursor.return_value = cur
    cur.fetchall.return_value = rows or []
    cur.fetchone.return_value = one
    cur.lastrowid = lastrowid
    return conn
#deliberately changed to fail
def test_health(client):
    assert client.get("/health").status_code == 201

def test_list_products(client):
    with patch.object(svc, "get_conn", return_value=fake_conn(rows=[(1, "Laptop", 999.0)])):
        r = client.get("/products")
    assert r.status_code == 200 and r.json[0]["name"] == "Laptop"

def test_product_not_found(client):
    with patch.object(svc, "get_conn", return_value=fake_conn(one=None)):
        assert client.get("/products/99").status_code == 404

def test_create_product(client):
    with patch.object(svc, "get_conn", return_value=fake_conn()):
        r = client.post("/products", json={"name": "Mouse", "price": 10})
    assert r.status_code == 201 and r.json["id"] == 5

def test_create_invalid(client):
    assert client.post("/products", json={"price": 10}).status_code == 400
