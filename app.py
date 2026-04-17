import psycopg2
import psycopg2.extras
import os
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from functools import wraps
import logging
from urllib.parse import urlparse
import sys

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')

# Database configuration
def get_db_connection():
    """Get PostgreSQL database connection"""
    try:
        # Check for Render's DATABASE_URL environment variable
        database_url = os.environ.get('DATABASE_URL')
        
        if database_url:
            # Parse DATABASE_URL for Render.com
            conn = psycopg2.connect(database_url, sslmode='require')
            logger.info("Connected to database via DATABASE_URL")
        else:
            # Local development with PostgreSQL
            conn = psycopg2.connect(
                host=os.environ.get('DB_HOST', 'localhost'),
                database=os.environ.get('DB_NAME', 'kerala_offices'),
                user=os.environ.get('DB_USER', 'postgres'),
                password=os.environ.get('DB_PASSWORD', 'postgres'),
                port=os.environ.get('DB_PORT', '5432')
            )
            logger.info("Connected to database via local configuration")
        
        return conn
    except Exception as e:
        logger.error(f"Database connection error: {e}")
        return None

def init_database_on_startup():
    """Initialize database tables and sample data on startup"""
    try:
        from init_db import init_database
        logger.info("Running database initialization...")
        init_database()
        logger.info("Database initialization completed")
        return True
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        return False

def get_db():
    """Get database cursor"""
    conn = get_db_connection()
    if conn:
        return conn
    return None

def login_required(f):
    """Decorator to require admin login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    """Homepage - User view"""
    return render_template('index.html')

@app.route('/api/districts')
def get_districts():
    """API endpoint to get all districts"""
    try:
        conn = get_db()
        if conn is None:
            logger.error("Database connection failed for districts endpoint")
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        
        # Check if districts table exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'districts'
            )
        """)
        table_exists = cursor.fetchone()[0]
        
        if not table_exists:
            logger.error("Districts table does not exist")
            cursor.close()
            conn.close()
            return jsonify({'error': 'Database not initialized. Please restart the application.'}), 500
        
        cursor.execute('SELECT id, district_name FROM districts ORDER BY district_name')
        districts = cursor.fetchall()
        cursor.close()
        conn.close()
        
        result = [dict(district) for district in districts]
        logger.debug(f"Loaded {len(result)} districts")
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error loading districts: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/offices/<int:district_id>')
def get_offices(district_id):
    """API endpoint to get offices by district"""
    try:
        conn = get_db()
        if conn is None:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cursor.execute('''
            SELECT id, office_name, latitude, longitude, address 
            FROM offices 
            WHERE district_id = %s 
            ORDER BY office_name
        ''', (district_id,))
        offices = cursor.fetchall()
        cursor.close()
        conn.close()
        
        result = [dict(office) for office in offices]
        logger.debug(f"Loaded {len(result)} offices for district {district_id}")
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error loading offices: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Admin login page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Simple authentication - in production, use proper password hashing
        admin_user = os.environ.get('ADMIN_USER', 'admin')
        admin_pass = os.environ.get('ADMIN_PASS', 'admin123')
        
        if username == admin_user and password == admin_pass:
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials', 'error')
    
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    """Admin logout"""
    session.pop('admin_logged_in', None)
    return redirect(url_for('index'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    """Admin dashboard"""
    try:
        conn = get_db()
        if conn is None:
            flash('Database connection failed', 'error')
            return render_template('admin_dashboard.html', districts=[], offices=[])
        
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cursor.execute('SELECT id, district_name FROM districts ORDER BY district_name')
        districts = cursor.fetchall()
        
        cursor.execute('''
            SELECT o.id, o.office_name, o.latitude, o.longitude, o.address, d.district_name
            FROM offices o
            JOIN districts d ON o.district_id = d.id
            ORDER BY d.district_name, o.office_name
        ''')
        offices = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return render_template('admin_dashboard.html', districts=districts, offices=offices)
    except Exception as e:
        logger.error(f"Error loading admin dashboard: {e}")
        flash(f'Error: {str(e)}', 'error')
        return render_template('admin_dashboard.html', districts=[], offices=[])

@app.route('/admin/district/add', methods=['POST'])
@login_required
def add_district():
    """Add new district"""
    district_name = request.form.get('district_name')
    
    if district_name:
        conn = get_db()
        try:
            cursor = conn.cursor()
            # Check if district already exists
            cursor.execute('SELECT id FROM districts WHERE district_name = %s', (district_name,))
            existing = cursor.fetchone()
            
            if existing:
                flash('District already exists!', 'error')
            else:
                cursor.execute('INSERT INTO districts (district_name) VALUES (%s)', (district_name,))
                conn.commit()
                flash('District added successfully!', 'success')
            cursor.close()
        except Exception as e:
            flash(f'Error: {str(e)}', 'error')
            conn.rollback()
        finally:
            conn.close()
    
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/office/add', methods=['POST'])
@login_required
def add_office():
    """Add new office"""
    district_id = request.form.get('district_id')
    office_name = request.form.get('office_name')
    latitude = request.form.get('latitude')
    longitude = request.form.get('longitude')
    address = request.form.get('address')
    
    if all([district_id, office_name, latitude, longitude]):
        conn = get_db()
        try:
            cursor = conn.cursor()
            # Check if office already exists in the same district
            cursor.execute('''
                SELECT id FROM offices 
                WHERE district_id = %s AND office_name = %s
            ''', (district_id, office_name))
            existing = cursor.fetchone()
            
            if existing:
                flash('Office already exists in this district!', 'error')
            else:
                cursor.execute('''
                    INSERT INTO offices (district_id, office_name, latitude, longitude, address)
                    VALUES (%s, %s, %s, %s, %s)
                ''', (district_id, office_name, latitude, longitude, address))
                conn.commit()
                flash('Office added successfully!', 'success')
            cursor.close()
        except Exception as e:
            flash(f'Error adding office: {str(e)}', 'error')
            conn.rollback()
        finally:
            conn.close()
    else:
        flash('Please fill all required fields', 'error')
    
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/office/edit/<int:office_id>', methods=['POST'])
@login_required
def edit_office(office_id):
    """Edit existing office"""
    office_name = request.form.get('office_name')
    latitude = request.form.get('latitude')
    longitude = request.form.get('longitude')
    address = request.form.get('address')
    
    if all([office_name, latitude, longitude]):
        conn = get_db()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE offices 
                SET office_name = %s, latitude = %s, longitude = %s, address = %s
                WHERE id = %s
            ''', (office_name, latitude, longitude, address, office_id))
            conn.commit()
            flash('Office updated successfully!', 'success')
            cursor.close()
        except Exception as e:
            flash(f'Error updating office: {str(e)}', 'error')
            conn.rollback()
        finally:
            conn.close()
    else:
        flash('Please fill all required fields', 'error')
    
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/office/delete/<int:office_id>', methods=['POST'])
@login_required
def delete_office(office_id):
    """Delete office"""
    conn = get_db()
    try:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM offices WHERE id = %s', (office_id,))
        conn.commit()
        flash('Office deleted successfully!', 'success')
        cursor.close()
    except Exception as e:
        flash(f'Error deleting office: {str(e)}', 'error')
        conn.rollback()
    finally:
        conn.close()
    
    return redirect(url_for('admin_dashboard'))

@app.route('/health')
def health_check():
    """Health check endpoint"""
    try:
        conn = get_db()
        if conn:
            cursor = conn.cursor()
            cursor.execute('SELECT 1')
            cursor.close()
            conn.close()
            return jsonify({'status': 'healthy', 'database': 'connected'}), 200
        else:
            return jsonify({'status': 'unhealthy', 'database': 'connection failed'}), 500
    except Exception as e:
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

@app.route('/init-db')
def manual_init_db():
    """Manual database initialization endpoint (for debugging)"""
    try:
        from init_db import init_database
        init_database()
        return jsonify({'status': 'success', 'message': 'Database initialized successfully'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

if __name__ == '__main__':
    # Initialize database on startup
    logger.info("Starting application...")
    
    # Wait for database to be ready (important for Docker Compose)
    import time
    max_retries = 30
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            conn = get_db_connection()
            if conn:
                conn.close()
                logger.info("Database is ready!")
                break
        except Exception as e:
            logger.warning(f"Database not ready yet (attempt {retry_count + 1}/{max_retries}): {e}")
            time.sleep(2)
            retry_count += 1
    
    # Initialize database tables and sample data
    init_database_on_startup()
    
    port = int(os.environ.get('PORT', 8080))
    logger.info(f"Starting Flask application on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)
