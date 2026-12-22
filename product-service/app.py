import os
from flask import Flask, jsonify, request
import mysql.connector
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
PrometheusMetrics(app)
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
    cur.execute("CREATE TABLE IF NOT EXISTS products (id INT AUTO_INCREMENT PRIMARY KEY, "
                "name VARCHAR(100) NOT NULL, price DECIMAL(10,2) NOT NULL)")
    cur.execute("SELECT COUNT(*) FROM products")
    if cur.fetchone()[0] == 0:
        cur.executemany("INSERT INTO products (name, price) VALUES (%s, %s)",
                        [("Laptop", 999.0), ("Phone", 499.0), ("Headphones", 59.0)])
    conn.commit(); cur.close(); conn.close()
    _ready = True

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/products")
def list_products():
    ensure_table()
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT id, name, price FROM products")
    rows = cur.fetchall(); cur.close(); conn.close()
    return jsonify([{"id": r[0], "name": r[1], "price": float(r[2])} for r in rows])

@app.get("/products/<int:pid>")
def get_product(pid):
    ensure_table()
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT id, name, price FROM products WHERE id=%s", (pid,))
    r = cur.fetchone(); cur.close(); conn.close()
    if not r:
        return jsonify(error="product not found"), 404
    return jsonify(id=r[0], name=r[1], price=float(r[2]))

@app.post("/products")
def create_product():
    ensure_table()
    d = request.get_json(silent=True) or {}
    if not d.get("name") or not isinstance(d.get("price"), (int, float)) or d["price"] < 0:
        return jsonify(error="invalid input"), 400
    conn = get_conn(); cur = conn.cursor()
    cur.execute("INSERT INTO products (name, price) VALUES (%s, %s)", (d["name"], d["price"]))
    conn.commit(); pid = cur.lastrowid; cur.close(); conn.close()
    return jsonify(id=pid, name=d["name"], price=d["price"]), 201

@app.get("/compute")
def compute():
    n = min(int(request.args.get("n", 200000)), 2000000)
    total = 0
    for i in range(n):
        total += (i * i) % 7
    return jsonify(result=total)
