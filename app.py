import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, g

app = Flask(__name__)
app.secret_key = 'super_secret_ctf_key'
DATABASE = 'shop.db'

# --- Database Setup ---
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        # Create Users Table
        db.execute('''CREATE TABLE IF NOT EXISTS users 
                      (id INTEGER PRIMARY KEY, name TEXT, username TEXT, password TEXT, balance INTEGER)''')
        db.commit()

# --- Routes ---

@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        try:
            # Give new users $100 to start
            db.execute("INSERT INTO users (name, username, password, balance) VALUES (?, ?, ?, ?)", 
                       (name, username, password, 100))
            db.commit()
            return redirect(url_for('login'))
        except:
            return "Username taken or error."
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password)).fetchone()
        if user:
            session['user_id'] = user['id']
            session['name'] = user['name']
            return redirect(url_for('dashboard'))
        else:
            return "Invalid Credentials"
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    return render_template('dashboard.html', user=user)

@app.route('/buy', methods=['GET', 'POST'])
def buy():
    if 'user_id' not in session: return redirect(url_for('login'))

    # Hardcoded products for the shop
    products = [
        {"id": 1, "name": "Apple", "price": 10},
        {"id": 2, "name": "Laptop", "price": 500},
        {"id": 3, "name": "Super Car", "price": 20000},
        {"id": 4, "name": "CTF Flag", "price": 1000000} # User can't afford this normally
    ]

    if request.method == 'POST':
        # --- THE VULNERABILITY IS HERE ---
        # We accept the price directly from the form (user input) rather than looking it up in the DB
        item_price = int(request.form['price']) 
        item_name = request.form['item_name']
        
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
        current_balance = user['balance']

        # Logic: If you pay a negative amount, you are technically adding money to your account
        # The Vulnerability: We check if (balance >= price), but if price is -100, 
        # the formula becomes: New Balance = 100 - (-100) = 200.
        
        if current_balance >= item_price:
            new_balance = current_balance - item_price
            db.execute("UPDATE users SET balance = ? WHERE id = ?", (new_balance, session['user_id']))
            db.commit()
            
            # WINNING CONDITION: If the user managed to pay a negative amount
            if item_price < 0:
                return f"<h1>Startled Merchant: Wait, you paid negative money? Here is your refund receipt: CTF{{n3v3r_tru5t_cl13nt_1nput}}</h1>"
            
            return f"Successfully bought {item_name}! New Balance: {new_balance}. <a href='/dashboard'>Back</a>"
        else:
            return "Insufficient Funds! <a href='/buy'>Back</a>"

    return render_template('buy.html', products=products)

@app.route('/sell')
def sell():
    return "<h1>Sell Feature Coming Soon</h1><a href='/dashboard'>Back</a>"

if __name__ == '__main__':
    init_db()
    app.run(host='127.0.0.1', port=5001, debug=False)
