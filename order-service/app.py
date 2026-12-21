import os, requests
from flask import Flask, jsonify, request
import mysql.connector
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
PrometheusMetrics(app)
PRODUCT_URL = os.getenv("PRODUCT_URL", "http://product-service:5001")
_ready = False

def get_conn():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "mysql"), user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", "root123"), database=os.getenv("DB_NAME", "shop"))

def ensure_table():
    global _ready
    if _ready:
        return
    conn = get_conn(); cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS orders (id INT AUTO_INCREMENT PRIMARY KEY, "
                "product_id INT NOT NULL, quantity INT NOT NULL, total DECIMAL(10,2) NOT NULL)")
    conn.commit(); cur.close(); conn.close()
    _ready = True

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/orders")
def list_orders():
    ensure_table()
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT id, product_id, quantity, total FROM orders ORDER BY id DESC LIMIT 20")
    rows = cur.fetchall(); cur.close(); conn.close()
    return jsonify([{"id": r[0], "product_id": r[1], "quantity": r[2], "total": float(r[3])} for r in rows])

@app.post("/orders")
def create_order():
    ensure_table()
    d = request.get_json(silent=True) or {}
    pid, qty = d.get("product_id"), d.get("quantity", 1)
    if not isinstance(pid, int) or not isinstance(qty, int) or qty <= 0:
        return jsonify(error="invalid input"), 400
    r = requests.get(f"{PRODUCT_URL}/products/{pid}", timeout=5)
    if r.status_code != 200:
        return jsonify(error="product not found"), 404
    total = float(r.json()["price"]) * qty
    conn = get_conn(); cur = conn.cursor()
    cur.execute("INSERT INTO orders (product_id, quantity, total) VALUES (%s,%s,%s)", (pid, qty, total))
    conn.commit(); oid = cur.lastrowid; cur.close(); conn.close()
    return jsonify(id=oid, product_id=pid, quantity=qty, total=total), 201
