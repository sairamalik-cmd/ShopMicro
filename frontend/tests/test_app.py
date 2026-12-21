from unittest.mock import MagicMock, patch
import app as svc

def resp(data, status=201):
    m = MagicMock(status_code=status); m.json.return_value = data
    return m

def test_health():
    assert svc.app.test_client().get("/health").status_code == 200

def test_home_renders_products():
    products = resp([{"id": 1, "name": "Laptop", "price": 999.0}], 200)
    orders = resp([], 200)
    with patch.object(svc.requests, "get", side_effect=[products, orders]):
        r = svc.app.test_client().get("/")
    assert r.status_code == 200 and b"Laptop" in r.data

def test_add_product_redirects():
    with patch.object(svc.requests, "post", return_value=resp({}, 201)):
        r = svc.app.test_client().post("/add-product", data={"name": "Pen", "price": "2"})
    assert r.status_code == 302 and "Product" in r.location
