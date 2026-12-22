import os, requests
from flask import Flask, redirect, render_template_string, request, url_for, jsonify
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
PrometheusMetrics(app)
PRODUCT_URL = os.getenv("PRODUCT_URL", "http://product-service:5001")
ORDER_URL = os.getenv("ORDER_URL", "http://order-service:5002")

PAGE = """<!doctype html><html><head><title>ShopMicro</title><style>body{font-family:Segoe UI,Arial,sans-serif;max-width:860px;margin:30px auto;padding:0 16px;color:#1f2937}h1{color:#1f4e9e}table{border-collapse:collapse;width:100%;margin-bottom:16px}th,td{border:1px solid #d1d5db;padding:8px;text-align:left}th{background:#1f4e9e;color:#fff}input{padding:8px;margin-right:6px;border:1px solid #9ca3af;border-radius:4px}button{padding:8px 16px;background:#1f4e9e;color:#fff;border:0;border-radius:4px;cursor:pointer}p#message{font-weight:600;color:#047857}</style></head><body>
<h1 id="title">ShopMicro</h1>
<p id="message">{{ msg }}</p>
<h2>Products</h2>
<table id="product-table" border="1"><tr><th>ID</th><th>Name</th><th>Price</th></tr>
{% for p in products %}<tr><td>{{ p.id }}</td><td>{{ p.name }}</td><td>{{ p.price }}</td></tr>{% endfor %}
</table>
<h2>Add product</h2>
<form id="add-product-form" method="post" action="/add-product">
 <input id="p-name" name="name" placeholder="name"><input id="p-price" name="price" placeholder="price">
 <button id="add-btn" type="submit">Add</button></form>
<h2>Place order</h2>
<form id="order-form" method="post" action="/order">
 <input id="o-product-id" name="product_id" placeholder="product id">
 <input id="o-qty" name="quantity" placeholder="quantity">
 <button id="order-btn" type="submit">Order</button></form>
<h2>Recent orders</h2>
<table id="orders-table" border="1"><tr><th>ID</th><th>Product</th><th>Qty</th><th>Total</th></tr>
{% for o in orders %}<tr><td>{{ o.id }}</td><td>{{ o.product_id }}</td><td>{{ o.quantity }}</td><td>{{ o.total }}</td></tr>{% endfor %}
</table></body></html>"""

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/")
def home():
    p = requests.get(f"{PRODUCT_URL}/products", timeout=5); p.raise_for_status()
    o = requests.get(f"{ORDER_URL}/orders", timeout=5); o.raise_for_status()
    return render_template_string(PAGE, products=p.json(), orders=o.json(), msg=request.args.get("msg", ""))

@app.post("/add-product")
def add_product():
    r = requests.post(f"{PRODUCT_URL}/products",
                      json={"name": request.form["name"], "price": float(request.form["price"])}, timeout=5)
    return redirect(url_for("home", msg="Product added" if r.status_code == 201 else "Error adding product"))

@app.post("/order")
def order():
    r = requests.post(f"{ORDER_URL}/orders",
                      json={"product_id": int(request.form["product_id"]),
                            "quantity": int(request.form["quantity"])}, timeout=5)
    msg = "Order placed" if r.status_code == 201 else "Error: " + r.json().get("error", "failed")
    return redirect(url_for("home", msg=msg))
