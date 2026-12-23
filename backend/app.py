import os, time
from flask import Flask, jsonify, request
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)
CORS(app)

def db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "stockuser"),
        password=os.getenv("DB_PASSWORD", "change_stock_password"),
        database=os.getenv("DB_NAME", "stockmaster"),
        connection_timeout=5
    )

def initialize():
    for attempt in range(30):
        try:
            conn = db()
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(160) NOT NULL,
                    sku VARCHAR(60) NOT NULL UNIQUE,
                    category VARCHAR(80) NOT NULL,
                    quantity INT NOT NULL DEFAULT 0,
                    price DECIMAL(12,2) NOT NULL DEFAULT 0,
                    reorder_level INT NOT NULL DEFAULT 5,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
            cur.close()
            conn.close()
            return
        except Error:
            if attempt == 29:
                raise
            time.sleep(2)

def rows_to_dict(cursor, rows):
    keys = [d[0] for d in cursor.description]
    return [dict(zip(keys, row)) for row in rows]

@app.get("/health")
def health():
    try:
        conn = db()
        conn.close()
        return jsonify(status="healthy", database="connected")
    except Error as exc:
        return jsonify(status="unhealthy", error=str(exc)), 503

@app.get("/api/products")
def list_products():
    conn = db()
    cur = conn.cursor()
    cur.execute("SELECT id,name,sku,category,quantity,price,reorder_level FROM products ORDER BY id DESC")
    result = rows_to_dict(cur, cur.fetchall())
    cur.close(); conn.close()
    for item in result:
        item["price"] = float(item["price"])
    return jsonify(result)

@app.post("/api/products")
def create_product():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    sku = (data.get("sku") or "").strip().upper()
    category = (data.get("category") or "General").strip()
    try:
        quantity = int(data.get("quantity", 0))
        price = float(data.get("price", 0))
        reorder = int(data.get("reorder_level", 5))
    except (ValueError, TypeError):
        return jsonify(error="Quantity, price and reorder level must be numbers"), 400
    if not name or not sku:
        return jsonify(error="Product name and SKU are required"), 400
    if quantity < 0 or price < 0 or reorder < 0:
        return jsonify(error="Numeric values cannot be negative"), 400
    conn = db(); cur = conn.cursor()
    try:
        cur.execute("INSERT INTO products(name,sku,category,quantity,price,reorder_level) VALUES(%s,%s,%s,%s,%s,%s)",
                    (name[:160], sku[:60], category[:80], quantity, price, reorder))
        conn.commit()
        product_id = cur.lastrowid
    except Error as exc:
        conn.rollback(); cur.close(); conn.close()
        return jsonify(error="Could not add product. Check that the SKU is unique.", detail=str(exc)), 400
    cur.close(); conn.close()
    return jsonify(id=product_id, message="Product created"), 201

@app.put("/api/products/<int:product_id>")
def update_product(product_id):
    data = request.get_json(silent=True) or {}
    try:
        quantity = int(data.get("quantity", 0))
        price = float(data.get("price", 0))
        reorder = int(data.get("reorder_level", 5))
    except (ValueError, TypeError):
        return jsonify(error="Invalid numeric values"), 400
    if quantity < 0 or price < 0 or reorder < 0:
        return jsonify(error="Numeric values cannot be negative"), 400
    conn = db(); cur = conn.cursor()
    cur.execute("UPDATE products SET quantity=%s, price=%s, reorder_level=%s WHERE id=%s",
                (quantity, price, reorder, product_id))
    conn.commit(); changed = cur.rowcount
    cur.close(); conn.close()
    if not changed:
        return jsonify(error="Product not found or unchanged"), 404
    return jsonify(message="Product updated")

@app.delete("/api/products/<int:product_id>")
def delete_product(product_id):
    conn = db(); cur = conn.cursor()
    cur.execute("DELETE FROM products WHERE id=%s", (product_id,))
    conn.commit(); changed = cur.rowcount
    cur.close(); conn.close()
    if not changed:
        return jsonify(error="Product not found"), 404
    return jsonify(message="Product deleted")

if __name__ == "__main__":
    initialize()
    app.run(host="0.0.0.0", port=5000)
