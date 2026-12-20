# QuickBite — Flask Food Delivery Demo

A beginner-friendly food delivery website using HTML, CSS, Bootstrap 5, JavaScript, Flask and SQLite.

## Features
- Home page with food categories and product cards
- Add to cart, update quantities and remove items
- Registration and login (passwords are securely hashed)
- Checkout with delivery address
- Order history and order tracking page
- Animated delivery rider / moving scooter on the tracking page

## Run on macOS / Windows / Linux
1. Install Python 3.10 or newer.
2. Open this folder in VS Code.
3. Create and activate a virtual environment:

   macOS / Linux:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

   Windows:
   ```powershell
   py -m venv venv
   venv\Scripts\activate
   ```

4. Install packages:
   ```bash
   pip install -r requirements.txt
   ```
5. Start the website:
   ```bash
   python app.py
   ```
6. Open http://127.0.0.1:5000 in your browser.

The SQLite database is created automatically on first run.

## Important
This is a local learning/demo project. The rider movement is a front-end animation, not live GPS tracking. Payments, SMS/email OTP, maps and real delivery-partner integration are not connected. Before public deployment, set a strong `SECRET_KEY`, turn off Flask debug mode, add CSRF protection, validate all inputs, and use HTTPS.
