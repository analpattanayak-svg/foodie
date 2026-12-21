from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, os
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-for-production")
DB = os.path.join(os.path.dirname(__file__), "food_delivery.db")

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL, password TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            items TEXT NOT NULL, total REAL NOT NULL, address TEXT NOT NULL,
            status TEXT DEFAULT 'Order confirmed', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")

PRODUCTS = [
    {"id": 1, "name": "Classic Veg Burger", "category": "Burgers", "price": 99, "emoji": "🍔", "desc": "Fresh veggie patty and sauce"},
    {"id": 2, "name": "Cheese Burger", "category": "Burgers", "price": 139, "emoji": "🍔", "desc": "Cheesy and delicious"},
    {"id": 3, "name": "Margherita Pizza", "category": "Pizza", "price": 199, "emoji": "🍕", "desc": "Cheese, tomato and basil"},
    {"id": 4, "name": "Farmhouse Pizza", "category": "Pizza", "price": 279, "emoji": "🍕", "desc": "Loaded with fresh vegetables"},
    {"id": 5, "name": "Veg Biryani", "category": "Meals", "price": 149, "emoji": "🍛", "desc": "Aromatic rice and vegetables"},
    {"id": 6, "name": "Paneer Thali", "category": "Meals", "price": 189, "emoji": "🍱", "desc": "A complete Indian meal"},
    {"id": 7, "name": "French Fries", "category": "Snacks", "price": 79, "emoji": "🍟", "desc": "Crispy golden fries"},
    {"id": 8, "name": "Cold Coffee", "category": "Drinks", "price": 89, "emoji": "🥤", "desc": "Chilled creamy coffee"},
    {"id": 9, "name": "Chocolate Shake", "category": "Drinks", "price": 109, "emoji": "🥛", "desc": "Chocolate milkshake"},
]

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.context_processor
def common():
    return {"cart_count": sum(session.get("cart", {}).values())}

@app.route("/")
def home():
    category = request.args.get("category", "All")
    products = PRODUCTS if category == "All" else [p for p in PRODUCTS if p["category"] == category]
    return render_template("index.html", products=products, categories=["All", "Burgers", "Pizza", "Meals", "Snacks", "Drinks"], active=category)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name, email, password = request.form.get("name","").strip(), request.form.get("email","").strip().lower(), request.form.get("password","")
        if not name or not email or len(password) < 6:
            flash("Enter your name, a valid email and a password of at least 6 characters.", "danger")
            return render_template("register.html")
        try:
            with db() as con:
                con.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                            (name, email, generate_password_hash(password)))
            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That email is already registered.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session["user_id"], session["user_name"] = user["id"], user["name"]
            flash("Welcome back!", "success")
            return redirect(url_for("home"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))

@app.route("/add-to-cart/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    if not any(p["id"] == product_id for p in PRODUCTS):
        return jsonify({"ok": False}), 404
    cart = session.get("cart", {})
    key = str(product_id)
    cart[key] = min(int(cart.get(key, 0)) + 1, 20)
    session["cart"] = cart
    flash("Item added to your cart.", "success")
    return redirect(request.referrer or url_for("home"))

@app.route("/cart")
def cart():
    cart_data, total = [], 0
    for p in PRODUCTS:
        qty = int(session.get("cart", {}).get(str(p["id"]), 0))
        if qty:
            item_total = p["price"] * qty
            cart_data.append({**p, "qty": qty, "item_total": item_total})
            total += item_total
    return render_template("cart.html", items=cart_data, total=total)

@app.route("/update-cart", methods=["POST"])
def update_cart():
    cart = session.get("cart", {})
    for key, value in request.form.items():
        if key.startswith("qty_"):
            pid = key[4:]
            try: qty = max(0, min(20, int(value)))
            except ValueError: qty = 0
            if qty: cart[pid] = qty
            else: cart.pop(pid, None)
    session["cart"] = cart
    return redirect(url_for("cart"))

@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    cart_data, total = [], 0
    for p in PRODUCTS:
        qty = int(session.get("cart", {}).get(str(p["id"]), 0))
        if qty:
            cart_data.append({**p, "qty": qty})
            total += p["price"] * qty
    if not cart_data:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("home"))
    if request.method == "POST":
        address = request.form.get("address", "").strip()
        if len(address) < 8:
            flash("Please enter a complete delivery address.", "danger")
            return render_template("checkout.html", items=cart_data, total=total)
        summary = "; ".join(f'{p["name"]} x{p["qty"]}' for p in cart_data)
        with db() as con:
            cur = con.execute("INSERT INTO orders(user_id,items,total,address) VALUES(?,?,?,?)",
                              (session["user_id"], summary, total, address))
            order_id = cur.lastrowid
        session["cart"] = {}
        return redirect(url_for("track_order", order_id=order_id))
    return render_template("checkout.html", items=cart_data, total=total)

@app.route("/track/<int:order_id>")
@login_required
def track_order(order_id):
    with db() as con:
        order = con.execute("SELECT * FROM orders WHERE id=? AND user_id=?",
                            (order_id, session["user_id"])).fetchone()
    if not order:
        flash("Order not found.", "danger")
        return redirect(url_for("home"))
    return render_template("track.html", order=order)

@app.route("/my-orders")
@login_required
def my_orders():
    with db() as con:
        orders = con.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC",
                             (session["user_id"],)).fetchall()
    return render_template("orders.html", orders=orders)


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 8080))
    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )

