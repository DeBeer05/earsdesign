# Route to delete a product


import logging
import os
import sys
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file, send_from_directory, jsonify
from werkzeug.utils import secure_filename
import mysql.connector
import bcrypt
from datetime import timedelta
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from services.mail_service import send_order_confirmation, send_business_order_notification
import smtplib
import traceback
from datetime import date

# If using Flask-WTF, you can disable CSRF temporarily



app = Flask(__name__)
# Ensure stdout/stderr use UTF-8 to avoid Windows 'charmap' encode errors with emojis
try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass
app.config['WTF_CSRF_ENABLED'] = False
app.secret_key = '44dd295c28aa144776058e35731f41989a92590ecfaa3aeae575ced9a82dd88f'  # Used for sessions
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=15)
app.config['SQLALCHEMY_DATABASE_URI'] = ''  # Add your DB connection here
app.config['MAX_CONTENT_LENGTH'] = 2500 * 1024 * 1024  # 50 MB limit, adjust as needed



# Configure the Flask app for sending emails
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = ''
app.config['MAIL_PASSWORD'] = ''  # See Step 3
app.config['MAIL_DEFAULT_SENDER'] = ''

mail = Mail(app)

app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'images')

lang = 'nl'
# Make sure the folder exists
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])


# Ensure session language defaults to 'nl' on first request
@app.before_request
def ensure_default_language():
    if 'language' not in session:
        session['language'] = 'nl'



# MySQL config
db_config = {
    'host': '127.0.0.1',
    'user': 'root',
    'password': '',
    'database': ''
}
conn = mysql.connector.connect(**db_config)
def handle_exception(e):
    print("Error:", e)
    traceback.print_exc()
    return "Internal Server Error", 500

@app.route('/test-db')
def test_db_connection():
    try:
        # Attempt a simple database connection
        conn = mysql.connector.connect(
            host='127.0.0.1',
            user='root',
            password='',
            database=''
        )
        conn.close()
        return "Database connection successful!"
    except mysql.connector.Error as err:
        return f"Error connecting to database: {err}"

@app.route('/test-email')
def test_email():
    msg = Message(
        subject='Test Email',
        recipients=['chat42950@gmail.com'],
        body='This is a test email from Flask-Mail via Gmail!'
    )
    try:
        mail.send(msg)
        return 'Email sent successfully!'
    except Exception as e:
        return f'Error sending email: {e}'


def get_db_connection():
    try:
        print("🔍 Attempting to connect to the database...")
        conn = mysql.connector.connect(**db_config)
        print("✅ Database connection successful.")
        return conn
    except mysql.connector.Error as err:
        print(f"❌ DB connection failed: {err}")
        raise

import mysql.connector
import bcrypt

def validate_user(username: str, password: str):
    try:
        print(f"🔍 Connecting to database...")  # Debug: Confirm we're attempting a DB connection.
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        print(f"🔍 Executing query to find user: {username}")  # Debug: Confirm the query execution.
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        
        user = cursor.fetchone()
        print(f"🔍 User fetched: {user}")  # Debug: Confirm user was fetched.
        
        cursor.close()
        conn.close()
        
        if user:
            print(f"🔍 User found. Checking password...")  # Debug: Confirm we're checking the password.
            if bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
                print(f"✅ Password validated!")  # Debug: Confirm password is correct.
                return user
            else:
                print("❌ Password incorrect.")
        else:
            print("❌ User not found.")
            
    except mysql.connector.Error as err:
        print(f"❌ DB error: {err}")  # Error logging in case DB issues occur.
    except Exception as e:
        print(f"❌ Unexpected error: {e}")  # Catch all other exceptions.

    return None


def register_user(username: str, password: str) -> bool:
    hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (%s, %s, 'user')",
            (username, hashed_pw.decode('utf-8'),)
        )
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except mysql.connector.Error as err:
        print(f"DB error: {err}")
        return False
        
@app.route('/set_language/<lang>', methods=['GET'])
def set_language(lang):
    # Set the session language to 'nl' or 'en'
    if lang not in ['nl', 'en']:
        lang = 'nl'  # Default to 'nl' if an invalid language is selected
    session['language'] = lang
    return redirect(request.referrer)  # Redirect back to the page the user was on

@app.route('/', methods=['GET'])
def home():
    # Get the language from session, default to 'nl' if not set
    language = session.get('language', 'nl')

    # Increment visits count in the visits table
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # If you want to track by date, you can use a date column. For now, just increment a single row.
        cursor.execute("UPDATE visits SET visits = visits + 1 LIMIT 1")
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error incrementing visits: {e}")

    # Print the current language to the console for debugging
    print(f"Current language is: {language}")

    # Redirect root to dashboard
    return redirect(url_for('dashboard'))

# @app.route('/login')
# def login():
#     return "Login page stub"




@app.route('/login', methods=['GET', 'POST'])
def login():
    print("🔍 Inside /login")
    
    if request.method == 'POST':
        print("🔍 POST method triggered")
        
        # Extract form data
        username = request.form['username']
        password = request.form['password']
        print(f"🔍 Received form: {username=}, {password=}")
        
        try:
            # Try to validate the user
            print("trying to validate user")
            user = validate_user(username, password)
            print(f"✅ validate_user returned: {user}")
            
            if user:
                # Set session variables if user is found
                session.permanent = True
                session['username'] = user['username']
                session['role'] = user['role']
                flash("✅ Logged in successfully.")
                return redirect(url_for('dashboard'))
            else:
                flash("❌ Invalid credentials.")
                return render_template('login.html')
        
        except Exception as e:
            # If there's an error with user validation
            print(f"❌ Exception in validate_user: {e}")
            return "Error in user validation", 500
    
    return render_template('login.html')



@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if register_user(username, password):
            flash("✅ Registered successfully. You can now log in.")
            return redirect(url_for('login'))
        else:
            flash("❌ Registration failed. Username might already exist.")
    return render_template('register.html')

@app.route('/dashboard')
def dashboard():
    # Check if 'username' exists in session to determine if user is logged in
    if 'username' in session:
        username = session['username']
        role = session['role']
        language = session.get('language', 'nl')  # Default to 'nl' if no language is set
        print(f"Dashboard - Current Language: {language}")  # Corrected to use f-string
        return render_template('dashboard.html', username=username, role=role, language=language)
    else:
        flash("You are visiting the dashboard as a guest.")  # Flash message for guest users
        language = session.get('language', 'nl')  # Default to 'nl' if no language is set
        print(f"Dashboard - Current Language: {language}")  # Corrected to use f-string
        return render_template('dashboard.html', username=None, role=None, language=language)


@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out.")
    return redirect(url_for('login'))

@app.route('/account-settings', methods=['GET', 'POST'])
def account_settings():
    if 'username' not in session:
        return redirect(url_for('login'))

    username = session['username']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        email = request.form['email']
        phone = request.form['phone']
        street = request.form['address']
        house_number = request.form['house_number']
        postalcode = request.form['postalcode']
        cursor.execute(
            "UPDATE users SET email = %s, phone = %s, street = %s, house_number = %s, postalcode = %s, first_name = %s, last_name = %s  WHERE username = %s",
            (email, phone, street, house_number, postalcode, first_name, last_name, username)
        )
        
        conn.commit()
        flash("✅ Profile updated successfully.")
        
        

    cursor.execute("SELECT email, phone, street, house_number, postalcode, first_name, last_name FROM users WHERE username = %s", (username,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    return render_template('account_settings.html', user=user)
@app.route('/armbanden')
def armbanden():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT 
            p.id,
            pt.product_name,
            p.price,
            p.sold,
            p.on_hold,
            p.qty,
            pi.image_path
        FROM product p
        JOIN product_translation pt ON pt.product_id = p.id AND pt.language_code = 'nl'
        LEFT JOIN (
            SELECT product_id, image_path 
            FROM product_image 
            WHERE image_order = 1
        ) pi ON pi.product_id = p.id
        WHERE p.type = 'armband' AND p.on_hold = 0 AND p.sold = 0
    """)

    products = cursor.fetchall()
    cursor.close()
    connection.close()

    return render_template('armbanden.html', products=products)

@app.route('/ketting')
def ketting():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT 
            p.id,
            pt.product_name,
            p.price,
            p.sold,
            p.on_hold,
            p.qty,
            pi.image_path
        FROM product p
        JOIN product_translation pt ON pt.product_id = p.id AND pt.language_code = 'nl'
        LEFT JOIN (
            SELECT product_id, image_path 
            FROM product_image 
            WHERE image_order = 1
        ) pi ON pi.product_id = p.id
        WHERE p.type = 'ketting' AND p.on_hold = 0 AND p.sold = 0
    """)

    products = cursor.fetchall()
    cursor.close()
    connection.close()

    return render_template('ketting.html', products=products)

@app.route('/producten')
def producten():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Fetch armbanden
    cursor.execute("""
        SELECT 
            p.id,
            pt.product_name,
            p.price,
            p.sold,
            p.on_hold,
            p.qty,
            pi.image_path
        FROM product p
        JOIN product_translation pt ON pt.product_id = p.id AND pt.language_code = 'nl'
        LEFT JOIN (
            SELECT product_id, image_path 
            FROM product_image 
            WHERE image_order = 1
        ) pi ON pi.product_id = p.id
        WHERE p.type = 'armband' AND p.on_hold = 0 AND p.sold = 0
    """)

    armbanden = cursor.fetchall()

    # Fetch kettingen
    cursor.execute("""
        SELECT 
            p.id,
            pt.product_name,
            p.price,
            p.sold,
            p.on_hold,
            p.qty,
            pi.image_path
        FROM product p
        JOIN product_translation pt ON pt.product_id = p.id AND pt.language_code = 'nl'
        LEFT JOIN (
            SELECT product_id, image_path 
            FROM product_image 
            WHERE image_order = 1
        ) pi ON pi.product_id = p.id
        WHERE p.type = 'ketting' AND p.on_hold = 0 AND p.sold = 0
    """)

    kettingen = cursor.fetchall()
    cursor.close()
    connection.close()

    return render_template('producten.html', armbanden=armbanden, kettingen=kettingen)

@app.route('/sold')
def sold():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT 
            p.id,
            pt.product_name,
            p.price,
            p.sold,
            p.on_hold,
            p.qty,
            pi.image_path
        FROM product p
        JOIN product_translation pt ON pt.product_id = p.id AND pt.language_code = 'nl'
        LEFT JOIN (
            SELECT product_id, image_path 
            FROM product_image 
            WHERE image_order = 1
        ) pi ON pi.product_id = p.id
        WHERE p.sold = 1
    """)

    products = cursor.fetchall()
    cursor.close()
    connection.close()

    return render_template('sold.html', products=products)

@app.route('/ketting/product_id=<int:product_id>')
def product_details(product_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT 
            p.id,
            p.price,
            p.qty,
            p.sold,
            pt.product_name,
            pt.about,
            pt.description,
            pt.overig,
            pt.kleur,
            pt.lengte,
            pt.gewicht,
            pt.grootte_kraal,
            pt.ivoor,
            pt.svarovski,
            pt.grade,
            pt.material,
            pt.about_en,
            pt.kleur_en
        FROM product p
        JOIN product_translation pt ON pt.product_id = p.id 
        WHERE p.id = %s
    """, (product_id,))
    product = cursor.fetchone()
    # Fetch all images for this product
    cursor.execute("SELECT image_path FROM product_image WHERE product_id = %s ORDER BY image_order ASC", (product_id,))
    images = [row['image_path'] for row in cursor.fetchall()]
    cursor.close()
    connection.close()

    if not product:
        return "Product not found", 404

    return render_template('product_details.html', product=product, images=images)

@app.route('/armbanden/product_id=<int:product_id>')
def product_detailsa(product_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT 
            p.id,
            p.price,
            p.qty,
            p.sold,
            pt.product_name,
            pt.about,
            pt.description,
            pt.overig,
            pt.kleur,
            pt.lengte,
            pt.gewicht,
            pt.grootte_kraal,
            pt.ivoor,
            pt.svarovski,
            pt.grade,
            pt.material
        FROM product p
        JOIN product_translation pt ON pt.product_id = p.id AND pt.language_code = 'nl'
        WHERE p.id = %s
    """, (product_id,))
    product = cursor.fetchone()
    # Fetch all images for this product
    cursor.execute("SELECT image_path FROM product_image WHERE product_id = %s ORDER BY image_order ASC", (product_id,))
    images = [row['image_path'] for row in cursor.fetchall()]
    cursor.close()
    connection.close()

    if not product:
        return "Product not found", 404

    return render_template('product_details.html', product=product, images=images)

@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    # Get the cart from the session, or initialize it as an empty list if not present
    cart = session.get('cart', [])
    
    # Check if the product is already in the cart
    if product_id not in cart:
        cart.append(product_id)  # Add the product if it's not already in the cart
        session['cart'] = cart
    else:
        # Show error message that the item is already in the cart
        if session.get('language') == 'nl':
            flash('Dit product staat al in je winkelwagen. Je kan maar 1 van elk product toevoegen.', 'error')
        else:
            flash('This item is already in your cart. You can only add 1 of each product.', 'error')
    
    return redirect(url_for('view_cart'))

@app.route('/winkelwagen')
def view_cart():
    cart = session.get('cart', [])
    
    if not cart:
        return render_template('cart.html', products=[])

    placeholders = ','.join(['%s'] * len(cart))
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    cursor.execute(f"""
        SELECT 
            p.id,
            pt.product_name,
            p.price,
            pi.image_path
        FROM product p
        JOIN product_translation pt ON pt.product_id = p.id AND pt.language_code = 'nl'
        LEFT JOIN (
            SELECT product_id, image_path FROM product_image WHERE image_order = 1
        ) pi ON pi.product_id = p.id
        WHERE p.id IN ({placeholders})
    """, cart)
    
    products = cursor.fetchall()
    cursor.close()
    connection.close()

    return render_template('cart.html', products=products)

@app.route('/info')
def info():
    return render_template('info.html')  # assuming you have templates/info.html

@app.route('/contact')
def contact():
    return render_template('info/contact.html')  # assuming you have templates/info.html
@app.route('/verkoop')
def verkoop():
    return render_template('info/verkoop.html')  # assuming you have templates/info.html
@app.route('/materiaal')
def materiaal():
    return render_template('info/materialen.html')  # assuming you have templates/info.html
@app.route('/links')
def links():
    return render_template('info/links.html')  # assuming you have templates/info.html

@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'maintainer':
        return "Unauthorized", 403

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT 
            p.id,
            pt.product_name,
            p.price,
            p.sold,
            p.qty,
            pi.image_path
        FROM product p
        JOIN product_translation pt ON pt.product_id = p.id 
        LEFT JOIN product_image pi ON pi.product_id = p.id AND pi.image_order = 1
        ORDER BY p.id DESC
    """)
    products = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template('admin/admin_dashboard.html', products=products)


@app.route('/admin/delete_product/<int:product_id>', methods=['POST'])
def delete_product(product_id):
    # Only allow admin/maintainer
    if session.get('role') != 'maintainer':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Delete from product_image, product_attribute, product_translation first (FK constraints)
        cursor.execute('DELETE FROM product_image WHERE product_id = %s', (product_id,))
        cursor.execute('DELETE FROM product_attribute WHERE product_id = %s', (product_id,))
        cursor.execute('DELETE FROM product_translation WHERE product_id = %s', (product_id,))
        cursor.execute('DELETE FROM product WHERE id = %s', (product_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        flash('Fout bij verwijderen van product.', 'error')
    finally:
        cursor.close()
        conn.close()
    flash('Product succesvol verwijderd.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/users', methods=['GET', 'POST'])
def admin_users():
    if session.get('role') != 'maintainer':
        return "Unauthorized", 403

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':
        user_id = request.form.get('user_id')
        new_role = request.form.get('role')
        
        if user_id and new_role in ['user', 'printer', 'maintainer']:
            cursor.execute(
                "UPDATE users SET role = %s WHERE id = %s",
                (new_role, user_id)
            )
            connection.commit()
            flash(f'User role updated successfully!', 'success')
        else:
            flash('Invalid user ID or role', 'error')

    cursor.execute("""
        SELECT *
        FROM users
       
    """)
    users = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template('admin/user_management.html', users=users)

@app.route('/admin/edit-product/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    if session.get('role') != 'maintainer':
        return "Unauthorized", 403

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        qty = request.form['qty']
        kleur = request.form['kleur']
        lengte = request.form['lengte']
        gewicht = request.form['gewicht']
        grootte_kraal = request.form['grootte_kraal']
        material = request.form['material']
        sold = int(request.form.get('sold', 0))
        type = request.form['type']
        over = request.form['over']
        over_en = request.form['about_en']
        kleur_en = request.form['kleur_en']

        cursor.execute("""
            UPDATE product SET price=%s, qty=%s, sold=%s, type=%s WHERE id=%s
        """, (price, qty, sold, type, product_id))

        cursor.execute("""
UPDATE product_translation
SET product_name=%s, kleur=%s, lengte=%s, gewicht=%s, grootte_kraal=%s, material=%s, about=%s, about_en=%s, kleur_en=%s
WHERE product_id=%s
 
        """, (name, kleur, lengte, gewicht, grootte_kraal, material, product_id, over, over_en, kleur_en ))

        connection.commit()
        cursor.close()
        connection.close()
        return redirect(url_for('admin_dashboard'))

    cursor.execute("""
        SELECT p.id, p.price, p.qty, p.sold,
               pt.product_name, pt.kleur, pt.lengte, pt.gewicht,
               pt.grootte_kraal, pt.material
        FROM product p
        JOIN product_translation pt ON pt.product_id = p.id 
        WHERE p.id = %s
    """, (product_id,))
    product = cursor.fetchone()

    cursor.close()
    connection.close()

    if not product:
        return "Product not found", 404

    return render_template('admin/edit_product.html', product=product)

@app.route('/admin/add_product', methods=['GET', 'POST'])
def add_product():
    if request.method == 'POST':
        name = request.form['name']
        try:
            price = float(request.form['price'])
        except ValueError:
            return "Invalid price input. Please enter a valid number."

        try:
            qty = int(request.form['qty'])
        except ValueError:
            return "Invalid quantity input. Please enter a valid number."

        type_ = request.form['type']
        image_files = request.files.getlist('images')
        image_filenames = []
        # Handle multiple image uploads
        for idx, image_file in enumerate(image_files):
            if image_file and image_file.filename != '':
                image_filename = secure_filename(image_file.filename)
                image_path = os.path.join(app.config['UPLOAD_FOLDER'], image_filename)
                image_file.save(image_path)
                image_filenames.append((image_filename, idx + 1))  # (filename, image_order)

        # Establish connection to DB
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()

        try:
            # Insert into the product table
            cursor.execute("""
                INSERT INTO product (price, type, qty)
                VALUES (%s, %s, %s)
            """, (price, type_, qty))
            conn.commit()

            # Get the ID of the inserted product
            product_id = cursor.lastrowid

            # Insert all images into the product_image table
            for image_filename, image_order in image_filenames:
                cursor.execute("""
                    INSERT INTO product_image (product_id, image_path, image_order)
                    VALUES (%s, %s, %s)
                """, (product_id, image_filename, image_order))
            if image_filenames:
                conn.commit()

            # Insert attributes into product_attribute table
            attributes = ['kleur', 'lengte', 'gewicht', 'grootte_kraal', 'ivoor', 'svarovski', 'grade']
            for attr in attributes:
                value = request.form.get(attr)
                if value:
                    cursor.execute(
                        "INSERT INTO product_attribute (product_id, attribute_name, attribute_value) VALUES (%s, %s, %s)",
                        (product_id, attr, value)
                    )
            conn.commit()

            # Insert product translation into the product_translation table (for language 'nl')
            product_name = request.form.get('name')
            about = request.form.get('about')
            description = request.form.get('description')
            overig = request.form.get('overig')
            kleur = request.form.get('kleur')
            lengte = request.form.get('lengte')
            gewicht = request.form.get('gewicht')
            grootte_kraal = request.form.get('grootte_kraal')
            ivoor = request.form.get('ivoor')
            svarovski = request.form.get('svarovski')
            grade = request.form.get('grade')
            material = request.form.get('material')
            language_code = 'nl'  # Always set to Dutch
            about_en = request.form.get('about_en')
            kleur_en = request.form.get('kleur_en')

            cursor.execute("""
                INSERT INTO product_translation (product_id, language_code, product_name, about, description, overig, 
                kleur, lengte, gewicht, grootte_kraal, ivoor, svarovski, grade, material,  about_en, 
                kleur_en)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (product_id, language_code, product_name, about, description, overig, kleur, lengte, gewicht, grootte_kraal, ivoor, 
                  svarovski, grade, material,  about_en,  kleur_en,  
                  ))
            conn.commit()

        except mysql.connector.Error as err:
            conn.rollback()  # Rollback if any error occurs during DB operations
            print(f"Error occurred: {err}")
            return "There was an error processing your request. Please try again later."

        finally:
            cursor.close()
            conn.close()
        
       

        # Redirect to the admin dashboard or a success page after successfully adding the product
        return redirect(url_for('admin_dashboard'))

    # If GET request or if POST falls through, render the form
    return render_template('admin/add_product.html')
@app.route('/admin/analytics')
def admin_analytics():
    # Only allow admin/maintainer
    if session.get('role') != 'maintainer':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Total sales
    cursor.execute("SELECT SUM(total_price) as total_sales FROM orders")
    sales_row = cursor.fetchone()
    total_sales = sales_row['total_sales'] if sales_row and sales_row['total_sales'] is not None else 0

    # Total visits
    try:
        cursor.execute("SELECT SUM(visits) as total_visits FROM visits")
        visits_row = cursor.fetchone()
        total_visits = visits_row['total_visits'] if visits_row and visits_row['total_visits'] is not None else 0
    except Exception:
        total_visits = 0

    cursor.close()
    conn.close()

    return render_template('admin/analytics.html', total_sales=total_sales, total_visits=total_visits)

# Dynamic content routes for admin dashboard
@app.route('/admin/add_product_content')
def admin_add_product_content():
    if session.get('role') != 'maintainer':
        return '<div style="text-align: center; padding: 40px; color: #d9534f;">⛔ Unauthorized</div>', 403

    html = '''
    <h3 style="color: #2d7a3d; margin-bottom: 20px;">➕ Nieuw Product Toevoegen</h3>
    <form method="POST" action="/admin/add_product" enctype="multipart/form-data" style="max-width: 100%;">
        
        <!-- Basis Informatie -->
        <div style="margin-bottom: 32px;">
            <h4 style="font-size: 18px; font-weight: 700; color: #2d7a3d; margin-bottom: 16px; padding-bottom: 12px; border-bottom: 2px solid #ECFBE3;">Basis Informatie</h4>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px;">
                <div>
                    <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Productnaam *</label>
                    <input type="text" name="name" required placeholder="bijv. Zilveren Armband" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px;">
                </div>
                <div>
                    <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Type *</label>
                    <select name="type" required style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px;">
                        <option value="">Selecteer type</option>
                        <option value="armband">Armband</option>
                        <option value="ketting">Ketting</option>
                    </select>
                </div>
            </div>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px;">
                <div>
                    <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Prijs (€) *</label>
                    <input type="number" step="0.01" name="price" required placeholder="0.00" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px;">
                </div>
                <div>
                    <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Voorraad *</label>
                    <input type="number" name="qty" required placeholder="0" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px;">
                </div>
            </div>
            
            <div style="margin-bottom: 20px;">
                <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Product Afbeeldingen</label>
                <input type="file" name="images" accept="image/*" multiple style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px;">
            </div>
        </div>
        
        <!-- Product Details -->
        <div style="margin-bottom: 32px;">
            <h4 style="font-size: 18px; font-weight: 700; color: #2d7a3d; margin-bottom: 16px; padding-bottom: 12px; border-bottom: 2px solid #ECFBE3;">Product Details</h4>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px;">
                <div>
                    <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Kleur</label>
                    <input type="text" name="kleur" placeholder="bijv. Zilver" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px;">
                </div>
                <div>
                    <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Lengte</label>
                    <input type="text" name="lengte" placeholder="bijv. 20cm" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px;">
                </div>
            </div>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px;">
                <div>
                    <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Gewicht</label>
                    <input type="text" name="gewicht" placeholder="bijv. 5g" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px;">
                </div>
                <div>
                    <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Grootte Kraal</label>
                    <input type="text" name="grootte_kraal" placeholder="bijv. 8mm" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px;">
                </div>
            </div>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px;">
                <div>
                    <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Ivoor</label>
                    <input type="text" name="ivoor" placeholder="bijv. Ja/Nee" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px;">
                </div>
                <div>
                    <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Svarovski</label>
                    <input type="text" name="svarovski" placeholder="bijv. Ja/Nee" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px;">
                </div>
            </div>
            
            <div style="margin-bottom: 20px;">
                <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Grade</label>
                <input type="text" name="grade" placeholder="bijv. Premium" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px;">
            </div>
            
            <div style="margin-bottom: 20px;">
                <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Over het product</label>
                <textarea name="about" placeholder="Beschrijf het product in het Nederlands" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px; min-height: 100px; font-family: inherit;"></textarea>
            </div>
        </div>
        
        <!-- Vertalingen -->
        <div style="margin-bottom: 32px;">
            <h4 style="font-size: 18px; font-weight: 700; color: #2d7a3d; margin-bottom: 16px; padding-bottom: 12px; border-bottom: 2px solid #ECFBE3;">Vertalingen (Engels)</h4>
            
            <div style="margin-bottom: 20px;">
                <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Productbeschrijving (Engels)</label>
                <textarea name="about_en" placeholder="Describe the product in English" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px; min-height: 100px; font-family: inherit;"></textarea>
            </div>
            
            <div style="margin-bottom: 20px;">
                <label style="display: block; font-weight: 600; margin-bottom: 8px; color: #333; font-size: 14px;">Kleur (Engels)</label>
                <textarea name="kleur_en" placeholder="Color in English" style="width: 100%; padding: 12px; border: 1px solid #e0e0e0; border-radius: 8px; font-size: 15px; min-height: 60px; font-family: inherit;"></textarea>
            </div>
        </div>
        
        <button type="submit" style="background: #2d7a3d; color: white; padding: 14px 28px; border: none; border-radius: 8px; font-size: 15px; font-weight: 600; cursor: pointer; transition: all 0.2s ease;">➕ Product Toevoegen</button>
    </form>
    '''
    return html

@app.route('/admin/users_content', methods=['GET', 'POST'])
def admin_users_content():
    if session.get('role') != 'maintainer':
        return '<div style="text-align: center; padding: 40px; color: #d9534f;">⛔ Unauthorized</div>', 403

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    cursor.close()
    connection.close()

    html = '<h3 style="color: #2d7a3d; margin-bottom: 20px;">👥 Gebruikersbeheer</h3>'
    html += '<table style="width: 100%; border-collapse: collapse;"><thead><tr style="background: #f9f9f9;">'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">ID</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Gebruikersnaam</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Email</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Rol</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Aanpassen</th></tr></thead><tbody>'
    
    if users:
        for user in users:
            html += f'<tr style="border-bottom: 1px solid #f0f0f0;"><td style="padding: 12px;"><strong>#{user["id"]}</strong></td>'
            html += f'<td style="padding: 12px;">{user["username"]}</td>'
            html += f'<td style="padding: 12px;">{user.get("email", "N/A")}</td>'
            html += f'<td style="padding: 12px;"><span style="background: #e3f2e8; color: #2d7a3d; padding: 4px 12px; border-radius: 12px; font-size: 12px; font-weight: 600;">{user["role"]}</span></td>'
            html += f'<td style="padding: 12px;"><form action="/admin/users" method="POST" style="display: flex; gap: 8px; align-items: center;">'
            html += f'<input type="hidden" name="user_id" value="{user["id"]}">'
            html += '<select name="role" required style="padding: 6px 10px; border: 1px solid #ddd; border-radius: 4px;">'
            for role in ['user', 'printer', 'maintainer']:
                selected = 'selected' if user['role'] == role else ''
                html += f'<option value="{role}" {selected}>{role.capitalize()}</option>'
            html += '</select><button type="submit" style="background: #007bff; color: white; padding: 6px 12px; border: none; border-radius: 4px; cursor: pointer;">Update</button></form></td></tr>'
    else:
        html += '<tr><td colspan="5" style="text-align: center; padding: 40px; color: #999;">Geen gebruikers gevonden</td></tr>'
    
    html += '</tbody></table>'
    return html

@app.route('/admin/orders_content')
def admin_orders_content():
    if session.get('role') != 'maintainer':
        return '<div style="text-align: center; padding: 40px; color: #d9534f;">⛔ Unauthorized</div>', 403
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders ORDER BY id DESC")
    orders = cursor.fetchall()
    cursor.close()
    conn.close()

    html = '<h3 style="color: #2d7a3d; margin-bottom: 20px;">📦 Bestellingen</h3>'
    html += '<table style="width: 100%; border-collapse: collapse;"><thead><tr style="background: #f9f9f9;">'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">ID</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Gebruiker</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Item</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Prijs</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Betaalmethode</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Datum</th></tr></thead><tbody>'
    
    if orders:
        for order in orders:
            created_at = order.get('created_at', 'N/A')
            if created_at and created_at != 'N/A':
                try:
                    created_at = created_at.strftime('%d-%m-%Y %H:%M')
                except:
                    pass
            
            # Handle None values for total_price
            total_price = order.get('total_price', 0)
            if total_price is None:
                total_price = 0
            
            html += f'<tr style="border-bottom: 1px solid #f0f0f0;"><td style="padding: 12px;"><strong>#{order["id"]}</strong></td>'
            html += f'<td style="padding: 12px;">{order["username"]}</td>'
            html += f'<td style="padding: 12px;">{order["item_name"]}</td>'
            html += f'<td style="padding: 12px;"><strong>€{total_price:.2f}</strong></td>'
            html += f'<td style="padding: 12px;"><span style="background: #f0f0f0; padding: 4px 8px; border-radius: 4px; font-size: 12px;">{order["payment_method"]}</span></td>'
            html += f'<td style="padding: 12px;">{created_at}</td></tr>'
    else:
        html += '<tr><td colspan="6" style="text-align: center; padding: 40px; color: #999;">Geen bestellingen gevonden</td></tr>'
    
    html += '</tbody></table>'
    return html

@app.route('/admin/analytics_content')
def admin_analytics_content():
    if session.get('role') != 'maintainer':
        return '<div style="text-align: center; padding: 40px; color: #d9534f;">⛔ Unauthorized</div>', 403
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Total sales
    cursor.execute("SELECT SUM(total_price) as total_sales FROM orders")
    sales_row = cursor.fetchone()
    total_sales = sales_row['total_sales'] if sales_row and sales_row['total_sales'] is not None else 0

    # Total visits
    try:
        cursor.execute("SELECT SUM(visits) as total_visits FROM visits")
        visits_row = cursor.fetchone()
        total_visits = visits_row['total_visits'] if visits_row and visits_row['total_visits'] is not None else 0
    except Exception:
        total_visits = 0

    # Count total orders
    cursor.execute("SELECT COUNT(*) as order_count FROM orders")
    order_row = cursor.fetchone()
    order_count = order_row['order_count'] if order_row else 0

    # Count total products
    cursor.execute("SELECT COUNT(*) as product_count FROM product")
    product_row = cursor.fetchone()
    product_count = product_row['product_count'] if product_row else 0

    cursor.close()
    conn.close()

    html = '<h3 style="color: #2d7a3d; margin-bottom: 24px;">📊 Analytics Dashboard</h3>'
    html += '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px;">'
    
    # Total Sales Card
    html += f'''
    <div style="background: linear-gradient(135deg, #2d7a3d 0%, #1f5a2d 100%); color: white; border-radius: 12px; padding: 24px;">
        <div style="font-size: 14px; opacity: 0.9; margin-bottom: 8px;">💰 Totale Omzet</div>
        <div style="font-size: 32px; font-weight: 700;">€{total_sales:.2f}</div>
    </div>
    '''
    
    # Total Orders Card
    html += f'''
    <div style="background: linear-gradient(135deg, #007bff 0%, #0056b3 100%); color: white; border-radius: 12px; padding: 24px;">
        <div style="font-size: 14px; opacity: 0.9; margin-bottom: 8px;">📦 Totale Bestellingen</div>
        <div style="font-size: 32px; font-weight: 700;">{order_count}</div>
    </div>
    '''
    
    # Total Products Card
    html += f'''
    <div style="background: linear-gradient(135deg, #28a745 0%, #1e7e34 100%); color: white; border-radius: 12px; padding: 24px;">
        <div style="font-size: 14px; opacity: 0.9; margin-bottom: 8px;">📦 Producten</div>
        <div style="font-size: 32px; font-weight: 700;">{product_count}</div>
    </div>
    '''
    
    # Total Visits Card
    html += f'''
    <div style="background: linear-gradient(135deg, #ffc107 0%, #d39e00 100%); color: white; border-radius: 12px; padding: 24px;">
        <div style="font-size: 14px; opacity: 0.9; margin-bottom: 8px;">👁️ Bezoeken</div>
        <div style="font-size: 32px; font-weight: 700;">{total_visits:,}</div>
    </div>
    '''
    
    html += '</div>'
    return html

@app.route('/checkout', methods=['GET'])
def checkout():
    return render_template('cart/checkout.html')
@app.route('/pay/<method>', methods=['GET', 'POST'])
def pay_with(method):
    # Redirect to the specific payment method route
    if method.lower() == 'overschrijving':
        return redirect(url_for('overschrijving'))
    elif method.lower() == 'betaalverzoek':
        return redirect(url_for('betaalverzoek'))
    elif method.lower() == 'paypal':
        return redirect(url_for('paypal_payment'))
    else:
        flash('{% if session.get("language") == "nl" %}Onbekende betaalmethode{% else %}Unknown payment method{% endif %}', 'error')
        return redirect(url_for('checkout'))
def send_order_email(user_data, item_names_str, total_price, payment_method="overschrijving"):
    """Send order summary to business email."""
    subject = "Nieuwe bestelling - EARS Design"
    recipient = "earsdesign1@gmail.com"

    email_body = f"""
    Er is een nieuwe bestelling geplaatst!

    Bestelgegevens:
    ----------------
    Producten: {item_names_str}
    Totale prijs: €{total_price:.2f}

    Klantinformatie:
    ----------------
    Naam: {user_data.get('first_name', '')} {user_data.get('last_name', '')}
    E-mail: {user_data.get('email', '')}
    Telefoon: {user_data.get('phone', '')}
    Adres: {user_data.get('street', '')} {user_data.get('house_number', '')}, {user_data.get('postalcode', '')}

    Betaalmethode: {payment_method}
    """

    msg = Message(subject=subject, recipients=[recipient], body=email_body)

    try:
        mail.send(msg)
        print("Order email sent successfully.")
    except Exception as e:
        print(f"Failed to send order email: {e}")


@app.route('/pay/overschrijving', methods=['GET', 'POST'])
def overschrijving():
    print("overschrijving route is defined")
    print(session.get('cart', []))

    user_data = {}

    username = session.get('username')
    if not username:
        username = 'anonymous'  # Fallback value

    if username != 'anonymous':
        user_data = get_user_info(username) or {}
        print("Fetched user data from database:", user_data)
    else:
        print("No user is logged in.")

    cart = session.get('cart', [])
    products = []
    total_price = 0.00

    if cart:
        placeholders = ', '.join(['%s'] * len(cart))
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(f"""
            SELECT 
                p.id,
                pt.product_name,
                p.price,
                pi.image_path
            FROM product p
            JOIN product_translation pt ON pt.product_id = p.id AND pt.language_code = 'nl'
            LEFT JOIN (
                SELECT product_id, image_path FROM product_image WHERE image_order = 1
            ) pi ON pi.product_id = p.id
            WHERE p.id IN ({placeholders})
        """, tuple(cart))
        products = cursor.fetchall()
        cursor.close()
        connection.close()

        total_price = round(sum(product['price'] for product in products), 2)

    if request.method == 'POST':
        form_data = {
            'email': request.form['email'],
            'phone': request.form['phone'],
            'first_name': request.form['first_name'],
            'last_name': request.form['last_name'],
            'street': request.form['street'],
            'house_number': request.form['house_number'],
            'postalcode': request.form['postalcode']
        }

        user_data.update(form_data)
        item_names = [product['product_name'] for product in products]
        item_names_str = ', '.join(item_names)

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO orders (item_name, username, payment_method, total_price)
            VALUES (%s, %s, %s, %s)
        """, (item_names_str, username, 'overschrijving', total_price))
        conn.commit()
        order_id = cursor.lastrowid
        
        # Update inventory: decrease qty by 1 for each product, set sold to 1 if qty reaches 0
        for product_id in cart:
            cursor.execute("""
                UPDATE product 
                SET qty = qty - 1, sold = IF(qty - 1 <= 0, 1, 0)
                WHERE id = %s
            """, (product_id,))
        conn.commit()
        cursor.close()
        conn.close()
        print("Order saved to database.")

        try:
            print("Sending HTML confirmation emails...")
            # Send customer confirmation email
            send_order_confirmation(
                recipient_email=user_data['email'],
                customer_name=f"{user_data['first_name']} {user_data['last_name']}",
                order_number=order_id,
                items=[{
                    'name': product['product_name'],
                    'price': f"{product['price']:.2f}"
                } for product in products],
                subtotal=f"{total_price:.2f}",
                total=f"{total_price:.2f}",
                payment_method="Overschrijving",
                address=f"{user_data['street']} {user_data['house_number']}, {user_data['postalcode']}"
            )
            
            # Send business notification email
            send_business_order_notification(
                business_email='3dbcrdesign@gmail.com',
                order_number=order_id,
                customer_name=f"{user_data['first_name']} {user_data['last_name']}",
                customer_email=user_data['email'],
                items=[{
                    'name': product['product_name'],
                    'price': f"{product['price']:.2f}"
                } for product in products],
                total=f"{total_price:.2f}",
                payment_method="Overschrijving",
                address=f"{user_data['street']} {user_data['house_number']}, {user_data['postalcode']}"
            )
            print("Emails sent successfully")
        except Exception as e:
            print("Error sending emails:", e)

        # Store products and total_price in session for thank_you page
        session['order_products'] = products
        # Ensure we store a JSON-serializable numeric type (float) not Decimal/str
        try:
            session['order_total'] = float(total_price)
        except Exception:
            session['order_total'] = 0.0
        
        # Clear cart after order
        session['cart'] = []
        return redirect(url_for('thank_you', order_id=order_id))

    return render_template('cart/overschrijving.html', user=user_data, total_price=total_price)


@app.route('/pay/betaalverzoek', methods=['GET', 'POST'])
def betaalverzoek():
    print("betaalverzoek route is defined")
    print(session.get('cart', []))

    user_data = {}
    username = session.get('username') or 'anonymous'

    if username != 'anonymous':
        user_data = get_user_info(username) or {}
        print("Fetched user data from database:", user_data)
    else:
        print("No user is logged in.")

    cart = session.get('cart', [])
    products = []
    total_price = 0.00

    if cart:
        placeholders = ', '.join(['%s'] * len(cart))
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(f"""
            SELECT 
                p.id,
                pt.product_name,
                p.price,
                pi.image_path
            FROM product p
            JOIN product_translation pt ON pt.product_id = p.id AND pt.language_code = 'nl'
            LEFT JOIN (
                SELECT product_id, image_path FROM product_image WHERE image_order = 1
            ) pi ON pi.product_id = p.id
            WHERE p.id IN ({placeholders})
        """, tuple(cart))
        products = cursor.fetchall()
        cursor.close()
        connection.close()

        total_price = round(sum(product['price'] for product in products), 2)

    if request.method == 'POST':
        form_data = {
            'email': request.form['email'],
            'phone': request.form['phone'],
            'first_name': request.form['first_name'],
            'last_name': request.form['last_name'],
            'street': request.form['street'],
            'house_number': request.form['house_number'],
            'postalcode': request.form['postalcode']
        }

        user_data.update(form_data)
        item_names = [product['product_name'] for product in products]
        item_names_str = ', '.join(item_names)

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO orders (item_name, username, payment_method, total_price)
            VALUES (%s, %s, %s, %s)
        """, (item_names_str, username, 'betaalverzoek', total_price))
        conn.commit()
        order_id = cursor.lastrowid
        
        # Update inventory: decrease qty by 1 for each product, set sold to 1 if qty reaches 0
        for product_id in cart:
            cursor.execute("""
                UPDATE product 
                SET qty = qty - 1, sold = IF(qty - 1 <= 0, 1, 0)
                WHERE id = %s
            """, (product_id,))
        conn.commit()
        cursor.close()
        conn.close()
        print("Order saved to database.")

        try:
            print("Sending HTML confirmation emails...")
            # Send customer confirmation email
            send_order_confirmation(
                recipient_email=user_data['email'],
                customer_name=f"{user_data['first_name']} {user_data['last_name']}",
                order_number=order_id,
                items=[{
                    'name': product['product_name'],
                    'price': f"{product['price']:.2f}"
                } for product in products],
                subtotal=f"{total_price:.2f}",
                total=f"{total_price:.2f}",
                payment_method="Betaalverzoek",
                address=f"{user_data['street']} {user_data['house_number']}, {user_data['postalcode']}"
            )
            
            # Send business notification email
            send_business_order_notification(
                business_email='3dbcrdesign@gmail.com',
                order_number=order_id,
                customer_name=f"{user_data['first_name']} {user_data['last_name']}",
                customer_email=user_data['email'],
                items=[{
                    'name': product['product_name'],
                    'price': f"{product['price']:.2f}"
                } for product in products],
                total=f"{total_price:.2f}",
                payment_method="Betaalverzoek",
                address=f"{user_data['street']} {user_data['house_number']}, {user_data['postalcode']}"
            )
            print("Emails sent successfully")
        except Exception as e:
            print("Error sending emails:", e)

        # Store products and total_price in session for thank_you page
        session['order_products'] = products
        # Ensure we store a JSON-serializable numeric type (float) not Decimal/str
        try:
            session['order_total'] = float(total_price)
        except Exception:
            session['order_total'] = 0.0
        
        # Clear cart after order
        session['cart'] = []
        return redirect(url_for('thank_you', order_id=order_id))

    return render_template('cart/betaalverzoek.html', user=user_data, total_price=total_price)

@app.route('/pay/paypal', methods=['GET'])
def paypal_payment():
    print("paypal_payment route is defined")
    print(session.get('cart', []))

    user_data = {}
    username = session.get('username')

    if username:
        user_data = get_user_info(username) or {}
        print("Fetched user data from database:", user_data)
    else:
        print("No user is logged in.")

    cart = session.get('cart', [])
    products = []
    total_price = 0.00

    if cart:
        placeholders = ', '.join(['%s'] * len(cart))
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(f"""
            SELECT 
                p.id,
                pt.product_name,
                p.price,
                pi.image_path
            FROM product p
            JOIN product_translation pt ON pt.product_id = p.id AND pt.language_code = 'nl'
            LEFT JOIN (
                SELECT product_id, image_path FROM product_image WHERE image_order = 1
            ) pi ON pi.product_id = p.id
            WHERE p.id IN ({placeholders})
        """, tuple(cart))
        products = cursor.fetchall()
        cursor.close()
        connection.close()

        total_price = round(sum(product['price'] for product in products), 2)

    return render_template('cart/paypal.html', user=user_data, total_price=total_price)

@app.route('/paypal-order-complete', methods=['POST'])
def paypal_order_complete():
    try:
        # Check the content type of the incoming request
        if request.is_json:
            order_data = request.get_json()
        else:
            return jsonify({'error': 'Request content is not JSON'}), 400

        # Log the received data for debugging
        print("Received PayPal order data:", order_data)

        # Check if username exists in session
        username = session.get('username', 'guest')  # Default to 'guest' if no user is logged in

        # Extract the orderID from the PayPal response
        paypal_order_id = order_data.get('orderID')

        if not paypal_order_id:
            return jsonify({'error': 'No order ID provided'}), 400

        # Retrieve cart details from session (or wherever you store cart data)
        cart = session.get('cart', [])
        total_price = 0.00
        products = []
        customer_email = order_data.get('email', 'noemail@example.com')
        customer_name = order_data.get('name', 'Guest Customer')

        if cart:
            placeholders = ', '.join(['%s'] * len(cart))
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)
            cursor.execute(f"""
                SELECT 
                    pt.product_name,
                    p.price,
                    pi.image_path
                FROM product p
                JOIN product_translation pt ON pt.product_id = p.id AND pt.language_code = 'nl'
                LEFT JOIN product_image pi ON pi.product_id = p.id AND pi.image_order = 1
                WHERE p.id IN ({placeholders})
            """, tuple(cart))
            products = cursor.fetchall()
            cursor.close()
            connection.close()

            total_price = round(sum(p['price'] for p in products), 2)

        # Save the order in the database
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO orders (item_name, username, payment_method, total_price, paypal_order_id)
            VALUES (%s, %s, %s, %s, %s)
        """, (', '.join([product['product_name'] for product in products]), username, 'PayPal', total_price, paypal_order_id))
        conn.commit()
        order_id = cursor.lastrowid
        
        # Update inventory: decrease qty by 1 for each product, set sold to 1 if qty reaches 0
        for product_id in cart:
            cursor.execute("""
                UPDATE product 
                SET qty = qty - 1, sold = IF(qty - 1 <= 0, 1, 0)
                WHERE id = %s
            """, (product_id,))
        conn.commit()
        cursor.close()
        conn.close()

        try:
            print("Sending PayPal order confirmation emails...")
            # Send customer confirmation email
            send_order_confirmation(
                recipient_email=customer_email,
                customer_name=customer_name,
                order_number=order_id,
                items=[{
                    'name': product['product_name'],
                    'price': f"{product['price']:.2f}"
                } for product in products],
                subtotal=f"{total_price:.2f}",
                total=f"{total_price:.2f}",
                payment_method="PayPal",
                address="(Available in customer account)"
            )
            
            # Send business notification email
            send_business_order_notification(
                business_email='3dbcrdesign@gmail.com',
                order_number=order_id,
                customer_name=customer_name,
                customer_email=customer_email,
                items=[{
                    'name': product['product_name'],
                    'price': f"{product['price']:.2f}"
                } for product in products],
                total=f"{total_price:.2f}",
                payment_method="PayPal",
                address="(PayPal order - check PayPal for details)"
            )
            print("Emails sent successfully")
        except Exception as e:
            print(f"Error sending emails: {e}")

        # Clear cart and session data
        session.pop('cart', None)

        return jsonify({'success': True, 'message': 'Order completed successfully', 'order_id': order_id}), 200

    except Exception as e:
        # Log the exception for debugging
        print(f"Error processing PayPal order: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/pay/paypal/success', methods=['GET'])
def paypal_success():
    order_id = request.args.get('order_id')
    paypal_order_id = request.args.get('paypal_order_id')
    
    products = []
    total_price = 0
    
    # Fetch order details from database
    if order_id:
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT item_name, total_price FROM orders WHERE id = %s", (order_id,))
            order = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if order:
                # Parse item names (they're stored as comma-separated)
                item_names = [name.strip() for name in order['item_name'].split(',')]
                products = [{'name': name} for name in item_names]
                total_price = order['total_price']
        except Exception as e:
            print(f"Error fetching order details: {e}")
    
    return render_template('cart/paypal_success.html', order_id=order_id, paypal_order_id=paypal_order_id, products=products, total_price=total_price)


@app.route('/thankyou')
def thank_you():
    # Try to get order data from session first (set by payment routes)
    products = session.pop('order_products', None)
    total_price = session.pop('order_total', None)

    # Ensure numeric types after session deserialization
    if total_price is not None:
        try:
            total_price = float(total_price)
        except (TypeError, ValueError):
            total_price = 0.0

    if products is not None:
        # Session may have serialized Decimal/Decimal-like prices to strings — convert them
        try:
            for p in products:
                if 'price' in p:
                    p['price'] = float(p['price'])
        except Exception as e:
            print('Error converting product prices from session:', e)
    
    # Fallback to cart data if order data not in session
    if products is None:
        cart = session.get('cart', [])
        products = []
        total_price = 0.00

        if cart:
            placeholders = ', '.join(['%s'] * len(cart))
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)
            cursor.execute(f"""
                SELECT 
                    pt.product_name,
                    p.price,
                    pi.image_path
                FROM product p
                JOIN product_translation pt ON pt.product_id = p.id AND pt.language_code = 'nl'
                LEFT JOIN product_image pi ON pi.product_id = p.id AND pi.image_order = 1
                WHERE p.id IN ({placeholders})
            """, tuple(cart))
            products = cursor.fetchall()
            cursor.close()
            connection.close()

            total_price = round(sum(p['price'] for p in products), 2)

        # Clear session after showing summary
        session.pop('cart', None)
        session.pop('username', None)

    return render_template('thankyou.html', products=products, total_price=total_price)








        




def get_user_info(username: str) -> dict:
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT email, phone, first_name, last_name, street, house_number, postalcode
        FROM users
        WHERE username = %s
    """, (username,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user or {}

@app.route('/orders')
def orders():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders order by id DESC")
    orders = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin/orders.html', orders=orders)

@app.route('/user/<username>')
def user_orders(username):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM users WHERE username = %s ", (username,))
    user_orders = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('admin/user_orders.html', username=username, orders=user_orders)


@app.route('/account/orders')
def account_orders():
    # Require login
    username = session.get('username')
    if not username:
        flash('Please log in to view your orders.')
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("SELECT id, item_name, total_price, payment_method, created_at FROM orders WHERE username = %s ORDER BY id DESC", (username,))
        orders = cursor.fetchall()
    except Exception:
        # Fallback if created_at doesn't exist or other schema differences
        cursor.execute("SELECT id, item_name, total_price, payment_method FROM orders WHERE username = %s ORDER BY id DESC", (username,))
        orders = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('account_orders.html', orders=orders)





@app.route('/print_queue')
def print_queue():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT pq.id, s.name, pq.color FROM print_queue pq JOIN stl_files s ON pq.stl_file_id = s.id")
    queue = cursor.fetchall()

    cursor.execute("SELECT * FROM stl_files")
    files = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template('3d/print_queue.html', queue=queue, files=files)

@app.route('/add_to_queue', methods=['POST'])
def add_to_queue():
    file_id = int(request.form['file_id'])
    color = request.form['color']

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("INSERT INTO print_queue (stl_file_id, color) VALUES (%s, %s)", (file_id, color))
    conn.commit()

    cursor.close()
    conn.close()
    return redirect(url_for('print_queue'))

@app.route("/remove_from_print_queue/<int:queue_id>", methods=["POST"])
def remove_from_print_queue(queue_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM print_queue WHERE id = %s", (queue_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for("print_queue"))

@app.route('/3d_home')
def stl_viewer():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute('SELECT * FROM stl_files')
    stl_files = cursor.fetchall()

    cursor.close()
    conn.close()

    # Group STL files by category
    files_by_category = {}
    for file in stl_files:
        category = file['category']
        if category not in files_by_category:
            files_by_category[category] = []
        files_by_category[category].append(file)

    for file in stl_files:
        if 'image_path' in file and file['image_path']:
            file['image_filename'] = os.path.basename(file['image_path'].replace("\\", "/"))
        else:
            file['image_filename'] = None


    return render_template('3d/3d_home.html', files_by_category=files_by_category)

@app.route('/download/<int:file_id>')
def download_file(file_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT file_path, name FROM stl_files WHERE id = %s", (file_id,))
    file = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    if file:
        file_path = file['file_path']
        
        # Check if file_path is None or empty
        if not file_path:
            return "File path not available in the database", 400

        # Ensure that the file exists at the given file_path
        if os.path.exists(file_path):
            # Send the file as an attachment and use the original file name
            return send_file(file_path, as_attachment=True, download_name=file['name'])
        else:
            return "File not found on server", 404
    else:
        return "File not found in the database", 404
    


@app.route('/add_to_shop/<int:stl_file_id>', methods=['POST'])
def add_to_shop_post(stl_file_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch STL file info from the database based on the stl_file_id
    cursor.execute("SELECT * FROM stl_files WHERE id = %s", (stl_file_id,))
    stl_file = cursor.fetchone()

    # Get the color from the form
    color = request.form['color']
    price = stl_file['price']

    # Insert the STL file into the shop_items tab++++++++++le
    cursor.execute("""
        INSERT INTO shop_items (stl_file_id, price, color) 
        VALUES (%s, %s, %s)
    """, (stl_file_id, price, color))
    conn.commit()

    cursor.close()
    conn.close()

    # Redirect to the confirmation page
    return render_template('3d/add_to_shop_confirm.html', color=color, price=price)

@app.route('/add_to_shop/<int:stl_file_id>', methods=['GET'])
def add_to_shop(stl_file_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch STL file info from the database based on the stl_file_id
    cursor.execute("SELECT * FROM stl_files WHERE id = %s", (stl_file_id,))
    stl_file = cursor.fetchone()

    cursor.close()
    conn.close()

    # Return the form with the STL file info
    return render_template('3d/add_to_shop.html', stl_file=stl_file)

@app.route('/shop')
def shop():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT si.id, s.name, si.color, si.sold, si.price FROM shop_items si JOIN stl_files s ON si.stl_file_id = s.id")
    items = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template('3d/shop.html', items=items)

@app.route('/mark_sold/<int:id>', methods=['POST'])
def mark_sold(id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE shop_items SET sold = TRUE WHERE id = %s", (id,))
    conn.commit()

    cursor.close()
    conn.close()
    return redirect(url_for('shop'))

@app.route('/uploads/images/<filename>')
def upload_file(filename):
    return send_from_directory(os.path.join('uploads', 'images'), filename)
@app.route('/prints')
def prints():
    return render_template('prints.html')




@app.route('/filament')
def filament_manager():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM filaments")
    filaments = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template('3d/filament.html', filaments=filaments)

@app.route('/add_filament', methods=['POST'])
def add_filament():
    name = request.form['name']
    brand = request.form['brand']
    diameter = 1.75  # Default diameter (you may want to make this dynamic later)
    weight = float(request.form['weight'])  # Ensure weight is cast to a float
    color = request.form['color']

    # Connect to database
    conn = get_db_connection()
    cursor = conn.cursor()

    # Fix: Ensure the number of parameters matches the placeholders
    cursor.execute("INSERT INTO filaments (name, brand, diameter, weight, color) VALUES (%s, %s, %s, %s, %s)", 
                   (name, brand, diameter, weight, color))

    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for('filament'))


@app.route('/update_filament/<int:id>', methods=['POST'])
def update_filament(id):
    weight = float(request.form['weight'])

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE filaments SET weight = %s WHERE id = %s", (weight, id))
    conn.commit()

    cursor.close()
    conn.close()
    return redirect(url_for('filament_manager'))

@app.route('/delete_filament/<int:id>', methods=['POST'])
def delete_filament(id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM filaments WHERE id = %s", (id,))
    conn.commit()

    cursor.close()
    conn.close()
    return redirect(url_for('filament_manager'))

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        stl_file = request.files.get('stl_file')
        image_file = request.files.get('image_file')
        category = request.form['category']
        price = request.form['price']

        # Convert price to use dot as decimal separator
        price = price.replace(',', '.')

        # Check if STL file is provided
        if stl_file and stl_file.filename != '':
            # Debug: Log file size and filename
            file_size = len(stl_file.read())  # Get the size of the file
            stl_file.seek(0)  # Reset file pointer to the beginning after reading size
            logging.debug(f"Uploaded file size: {file_size} bytes")
            logging.debug(f"Uploaded file name: {stl_file.filename}")

            # Maximum allowed file size (e.g., 2500MB)
            max_file_size = 2500 * 1024 * 1024  # 2500 MB
            if file_size > max_file_size:
                # Log an error and return a clear message
                logging.error(f"File is too large. Size: {file_size} bytes, Max allowed: {max_file_size} bytes")
                return "File too large. Max size allowed: 2500 MB.", 400  # Return an error if the file exceeds the size limit

            # Sanitize STL file name
            stl_filename = secure_filename(stl_file.filename)
            stl_file_path = os.path.join('uploads', stl_filename).replace("\\", "/")
            
            # Create the uploads directory if it doesn't exist
            os.makedirs(os.path.dirname(stl_file_path), exist_ok=True)

            # Save the STL file to the server
            stl_file.save(stl_file_path)

            # Optional image file handling
            image_path = None
            if image_file and image_file.filename != '':  # Optional image file
                # Sanitize image file name
                image_filename = secure_filename(image_file.filename)
                image_path = os.path.join('uploads/images', image_filename).replace("\\", "/")
                
                # Create the images directory if it doesn't exist
                os.makedirs(os.path.dirname(image_path), exist_ok=True)

                # Save the image to the server
                image_file.save(image_path)

            # Save the file data into the database (both STL file path and image path)
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO stl_files (name, category, file_path, image_path, price) 
                VALUES (%s, %s, %s, %s, %s)
            """, (stl_filename, category, stl_file_path, image_path if image_path else None, price))
            conn.commit()

            cursor.close()
            conn.close()

            return redirect(url_for('stl_viewer'))  # Redirect to the STL viewer page

    return render_template('3d/upload.html')  # Render upload page for GET requests


@app.route('/calculate_price', methods=['GET', 'POST'])
def calc_price():
    final_price = None
    if request.method == 'POST':
        try:
            grams = float(request.form['grams'])
            base_price = grams / 4 / 10
            increased_price = base_price * 1.5  # add 50%
            final_price = round(increased_price + 3.2, 2)
        except ValueError:
            final_price = 'Invalid input'
    return render_template('3d/calculate_price.html', final_price=final_price)

# Dynamic content routes for 3D section
@app.route('/3d/upload_content')
def upload_content():
    return """
    <h3 style="color: #2d7a3d; margin-bottom: 20px;">⬆️ Upload 3D Model</h3>
    <form action="/upload" method="POST" enctype="multipart/form-data">
        <div style="margin-bottom: 20px;">
            <label style="display: block; font-weight: 600; margin-bottom: 8px;">3D Bestand (STL/3MF) *</label>
            <input type="file" name="stl_file" accept=".stl,.3mf" required style="width: 100%; padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px;">
        </div>
        <div style="margin-bottom: 20px;">
            <label style="display: block; font-weight: 600; margin-bottom: 8px;">Voorbeeldafbeelding (optioneel)</label>
            <input type="file" name="image_file" accept="image/*" style="width: 100%; padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px;">
        </div>
        <div style="margin-bottom: 20px;">
            <label style="display: block; font-weight: 600; margin-bottom: 8px;">Categorie *</label>
            <input type="text" name="category" required placeholder="bijv. Pokemon, Fidget" style="width: 100%; padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px;">
        </div>
        <div style="margin-bottom: 20px;">
            <label style="display: block; font-weight: 600; margin-bottom: 8px;">Prijs (€) *</label>
            <input type="text" name="price" required placeholder="bijv. 3.50" style="width: 100%; padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px;">
        </div>
        <button type="submit" style="background: #2d7a3d; color: white; padding: 12px 24px; border: none; border-radius: 6px; font-weight: 600; cursor: pointer;">✅ Upload Model</button>
    </form>
    """

@app.route('/3d/filament_content')
def filament_content():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM filaments")
    filaments = cursor.fetchall()
    cursor.close()
    conn.close()
    
    html = '<h3 style="color: #2d7a3d; margin-bottom: 20px;">🎨 Filament Beheer</h3>'
    html += '''
    <div style="background: #f9f9f9; padding: 20px; border-radius: 8px; margin-bottom: 24px;">
        <h4 style="margin-bottom: 12px;">➕ Nieuw Filament</h4>
        <form action="/add_filament" method="POST" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px;">
            <input type="text" name="name" placeholder="Naam" required style="padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px;">
            <input type="text" name="brand" placeholder="Merk" required style="padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px;">
            <input type="text" name="color" placeholder="Kleur" required style="padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px;">
            <input type="number" name="weight" placeholder="Gewicht (g)" required style="padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px;">
            <button type="submit" style="background: #28a745; color: white; padding: 10px; border: none; border-radius: 6px; font-weight: 600; cursor: pointer;">Toevoegen</button>
        </form>
    </div>
    <table style="width: 100%; border-collapse: collapse;">
        <thead>
            <tr style="background: #f9f9f9;">
                <th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Naam</th>
                <th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Merk</th>
                <th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Kleur</th>
                <th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Gewicht (g)</th>
                <th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Acties</th>
            </tr>
        </thead>
        <tbody>
    '''
    
    if filaments:
        for fil in filaments:
            html += f'''
            <tr style="border-bottom: 1px solid #f0f0f0;">
                <td style="padding: 12px;"><strong>{fil['name']}</strong></td>
                <td style="padding: 12px;">{fil['brand']}</td>
                <td style="padding: 12px;">{fil['color']}</td>
                <td style="padding: 12px;">
                    <form action="/update_filament/{fil['id']}" method="POST" style="display: flex; gap: 8px; align-items: center;">
                        <input type="number" name="weight" value="{fil['weight']}" min="0" required style="width: 80px; padding: 6px; border: 1px solid #ddd; border-radius: 4px;">
                        <button type="submit" style="background: #007bff; color: white; padding: 6px 12px; border: none; border-radius: 4px; cursor: pointer;">Update</button>
                    </form>
                </td>
                <td style="padding: 12px;">
                    <form action="/delete_filament/{fil['id']}" method="POST" style="display: inline;" onsubmit="return confirm('Verwijderen?');">
                        <button type="submit" style="background: #dc3545; color: white; padding: 6px 12px; border: none; border-radius: 4px; cursor: pointer;">Verwijder</button>
                    </form>
                </td>
            </tr>
            '''
    else:
        html += '<tr><td colspan="5" style="text-align: center; padding: 40px; color: #999;">Geen filament gevonden</td></tr>'
    
    html += '</tbody></table>'
    return html

@app.route('/3d/shop_content')
def shop_content():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT si.id, s.name, si.color, si.sold, si.price FROM shop_items si JOIN stl_files s ON si.stl_file_id = s.id")
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    
    html = '<h3 style="color: #2d7a3d; margin-bottom: 20px;">🛒 Shop Voorraad</h3>'
    html += '<table style="width: 100%; border-collapse: collapse;"><thead><tr style="background: #f9f9f9;">'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Naam</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Kleur</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Prijs</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Status</th>'
    html += '<th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Actie</th></tr></thead><tbody>'
    
    if items:
        for item in items:
            sold_style = 'text-decoration: line-through; color: #999;' if item['sold'] else ''
            status = '✓ Verkocht' if item['sold'] else '● Beschikbaar'
            status_color = '#dc3545' if item['sold'] else '#28a745'
            html += f'<tr style="border-bottom: 1px solid #f0f0f0;"><td style="padding: 12px; {sold_style}">{item["name"]}</td>'
            html += f'<td style="padding: 12px;">{item["color"]}</td>'
            html += f'<td style="padding: 12px;"><strong>€{item["price"]:.2f}</strong></td>'
            html += f'<td style="padding: 12px; color: {status_color}; font-weight: 600;">{status}</td><td style="padding: 12px;">'
            if not item['sold']:
                html += f'<form action="/mark_sold/{item["id"]}" method="POST" style="display: inline;" onsubmit="return confirm(\'Markeer als verkocht?\');"><button type="submit" style="background: #dc3545; color: white; padding: 6px 12px; border: none; border-radius: 4px; cursor: pointer;">Markeer Verkocht</button></form>'
            else:
                html += '<em style="color: #999;">-</em>'
            html += '</td></tr>'
    else:
        html += '<tr><td colspan="5" style="text-align: center; padding: 40px; color: #999;">Geen items in de shop</td></tr>'
    
    html += '</tbody></table>'
    return html

@app.route('/3d/calc_price_content', methods=['GET', 'POST'])
def calc_price_content():
    html = '<h3 style="color: #2d7a3d; margin-bottom: 20px;">💰 Prijs Calculator</h3>'
    html += '''
    <form method="POST" action="/3d/calc_price_content">
        <div style="margin-bottom: 20px;">
            <label style="display: block; font-weight: 600; margin-bottom: 8px;">Filament Gewicht (gram)</label>
            <input type="number" step="0.01" name="grams" placeholder="bijv. 25.5" required style="width: 100%; padding: 12px; border: 2px solid #e0e0e0; border-radius: 6px; font-size: 16px;">
        </div>
        <button type="submit" style="background: #2d7a3d; color: white; padding: 12px 24px; border: none; border-radius: 6px; font-weight: 600; cursor: pointer;">🧮 Bereken Prijs</button>
    </form>
    <div style="background: #f0f9f2; border-left: 4px solid #2d7a3d; padding: 16px; border-radius: 6px; margin-top: 20px;">
        <h4 style="font-size: 14px; font-weight: 600; color: #2d7a3d; margin-bottom: 8px;">📝 Berekeningsformule</h4>
        <p style="font-size: 13px; color: #666;">Basisprijs = (gram / 4) / 10 | Verkoopprijs = Basisprijs × 1.5 + €3.20</p>
    </div>
    '''
    
    if request.method == 'POST':
        try:
            grams = float(request.form['grams'])
            base_price = grams / 4 / 10
            increased_price = base_price * 1.5
            final_price = round(increased_price + 3.2, 2)
            html += f'''
            <div style="background: linear-gradient(135deg, #2d7a3d 0%, #1f5a2d 100%); color: white; border-radius: 12px; padding: 32px; text-align: center; margin-top: 24px;">
                <h3 style="font-size: 18px; margin-bottom: 12px; opacity: 0.9;">📊 Berekende Prijs</h3>
                <div style="font-size: 48px; font-weight: 700; margin-bottom: 8px;">€{final_price}</div>
                <div style="font-size: 14px; opacity: 0.8;">Inclusief materiaal, energie en afwerking</div>
            </div>
            '''
        except ValueError:
            html += '<div style="background: #ffe0e0; color: #8b3a3a; padding: 16px; border-radius: 6px; margin-top: 20px;">❌ Ongeldige invoer</div>'
    
    return html

@app.route('/3d/print_queue_content')
def print_queue_content():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT pq.id, s.name, pq.color FROM print_queue pq JOIN stl_files s ON pq.stl_file_id = s.id")
    queue = cursor.fetchall()
    cursor.execute("SELECT * FROM stl_files")
    files = cursor.fetchall()
    cursor.close()
    conn.close()
    
    html = '<h3 style="color: #2d7a3d; margin-bottom: 20px;">📋 Print Wachtrij</h3>'
    html += '''
    <div style="background: #f9f9f9; padding: 20px; border-radius: 8px; margin-bottom: 24px;">
        <h4 style="margin-bottom: 12px;">➕ Toevoegen aan Wachtrij</h4>
        <form action="/add_to_queue" method="POST" style="display: grid; grid-template-columns: 2fr 1fr auto; gap: 12px; align-items: end;">
            <div>
                <label style="display: block; margin-bottom: 6px; font-weight: 600; font-size: 14px;">STL Bestand</label>
                <select name="file_id" required style="width: 100%; padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px;">
                    <option value="" disabled selected>Selecteer...</option>
    '''
    for file in files:
        html += f'<option value="{file["id"]}">{file["name"]}</option>'
    
    html += '''
                </select>
            </div>
            <div>
                <label style="display: block; margin-bottom: 6px; font-weight: 600; font-size: 14px;">Kleur</label>
                <input type="text" name="color" placeholder="bijv. Groen" required style="width: 100%; padding: 10px; border: 2px solid #e0e0e0; border-radius: 6px;">
            </div>
            <button type="submit" style="background: #28a745; color: white; padding: 10px 20px; border: none; border-radius: 6px; font-weight: 600; cursor: pointer;">Toevoegen</button>
        </form>
    </div>
    <table style="width: 100%; border-collapse: collapse;">
        <thead>
            <tr style="background: #f9f9f9;">
                <th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0; width: 80px;">#</th>
                <th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Bestandsnaam</th>
                <th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0;">Kleur</th>
                <th style="padding: 12px; text-align: left; border-bottom: 2px solid #e0e0e0; width: 120px;">Actie</th>
            </tr>
        </thead>
        <tbody>
    '''
    
    if queue:
        for idx, item in enumerate(queue, 1):
            html += f'''
            <tr style="border-bottom: 1px solid #f0f0f0;">
                <td style="padding: 12px;"><span style="background: #2d7a3d; color: white; width: 32px; height: 32px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-weight: 700;">{idx}</span></td>
                <td style="padding: 12px;"><strong>{item["name"]}</strong></td>
                <td style="padding: 12px;">{item["color"]}</td>
                <td style="padding: 12px;">
                    <form action="/remove_from_print_queue/{item["id"]}" method="POST" style="display: inline;" onsubmit="return confirm('Verwijderen?');">
                        <button type="submit" style="background: #dc3545; color: white; padding: 6px 12px; border: none; border-radius: 4px; cursor: pointer;">Verwijder</button>
                    </form>
                </td>
            </tr>
            '''
    else:
        html += '<tr><td colspan="4" style="text-align: center; padding: 40px; color: #999;">Geen items in de wachtrij</td></tr>'
    
    html += '</tbody></table>'
    return html

##DAGBOEK

db_config_dagboek = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Berend2002!?',
    'database': 'dagboek'
}

def get_db_diary__connection():
    return mysql.connector.connect(**db_config_dagboek)


@app.route("/dagboek", methods=["GET", "POST"])
def diaryIndex():
    today = date.today()

    conn = get_db_diary__connection()
    cursor = conn.cursor(dictionary=True)

    # Get or create today's entry
    cursor.execute("SELECT * FROM dates WHERE conv_date = %s", (today,))
    date_entry = cursor.fetchone()

    if not date_entry:
        cursor.execute("INSERT INTO dates (conv_date) VALUES (%s)", (today,))
        conv_id = cursor.lastrowid
        conn.commit()
    else:
        conv_id = date_entry['conv_id']

    # Handle conversation post
    if request.method == "POST":
        convo_text = request.form.get("convo_text")
        if convo_text:
            cursor.execute("INSERT INTO convo (id, text) VALUES (%s, %s)", (conv_id, convo_text))
            conn.commit()

    # Get today's conversations
    cursor.execute("SELECT text FROM convo WHERE id = %s", (conv_id,))
    convos = cursor.fetchall()

    conn.close()
    return render_template("dagboek/index.html", convos=convos, today=today.strftime('%d-%m-%y'))


@app.route("/archive")
def archive():
    today = date.today()
    conn = get_db_diary__connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM dates WHERE conv_date < %s ORDER BY conv_date DESC", (today,))
    past_dates = cursor.fetchall()

    conn.close()
    return render_template("dagboek/archive.html", dates=past_dates)


@app.route("/entry/<int:conv_id>", methods=["GET", "POST"])
def entry(conv_id):
    conn = get_db_diary__connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch date
    cursor.execute("SELECT * FROM dates WHERE conv_id = %s", (conv_id,))
    date_row = cursor.fetchone()

    # Add extra info
    if request.method == "POST":
        extra = request.form.get("extra_info")
        if extra:
            cursor.execute("INSERT INTO extra_info (id, info) VALUES (%s, %s)", (conv_id, extra))
            conn.commit()

    # Get existing extra info
    cursor.execute("SELECT info FROM extra_info WHERE id = %s", (conv_id,))
    extras = cursor.fetchall()

    # 🔥 Fetch convo entries
    cursor.execute("SELECT text FROM convo WHERE id = %s", (conv_id,))
    convos = cursor.fetchall()

    conn.close()

    return render_template("dagboek/entry.html", date=date_row, extras=extras, convos=convos)







@app.before_request
def log_request_info():
    print(f"🔍 {request.method} {request.path} received")


@app.before_request
def make_session_permanent():
    session.permanent = True  # Refresh session on each request



if __name__ == '__main__':
    # Enable debug mode for auto-reload on file changes
    app.run(debug=True, host='0.0.0.0', port=8080)

