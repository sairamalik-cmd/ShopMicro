
import os
import mysql.connector
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
PrometheusMetrics(app)

_ready = False


def get_conn():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "mysql"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", "root123"),
        database=os.getenv("DB_NAME", "shop")
    )


def ensure_table():
    global _ready

    if _ready:
        return

    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            price DECIMAL(10,2) NOT NULL
        )
    """)

    conn.commit()
    cur.close()
    conn.close()

    _ready = True


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/products")
def list_products():
    ensure_table()

    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        "SELECT id, name, price FROM products ORDER BY id"
    )

    rows = cur.fetchall()

    cur.close()
    conn.close()

    return jsonify([
        {
            "id": row[0],
            "name": row[1],
            "price": float(row[2])
        }
        for row in rows
    ])


@app.get("/products/<int:product_id>")
def get_product(product_id):
    ensure_table()

    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        "SELECT id, name, price FROM products WHERE id = %s",
        (product_id,)
    )

    row = cur.fetchone()

    cur.close()
    conn.close()

    if row is None:
        return jsonify(error="Product not found"), 404

    return jsonify(
        id=row[0],
        name=row[1],
        price=float(row[2])
    )


@app.post("/products")
def create_product():
    ensure_table()

    data = request.get_json(silent=True) or {}

    name = data.get("name")
    price = data.get("price")

    if not isinstance(name, str) or not name.strip():
        return jsonify(error="Product name is required"), 400

    if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0:
        return jsonify(error="Valid product price is required"), 400

    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO products (name, price) VALUES (%s, %s)",
        (name.strip(), price)
    )

    conn.commit()
    product_id = cur.lastrowid

    cur.close()
    conn.close()

    return jsonify(
        id=product_id,
        name=name.strip(),
        price=float(price)
    ), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
