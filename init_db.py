import psycopg2
import os
import logging
from urllib.parse import urlparse
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_db_connection():
    """Get PostgreSQL database connection with retry"""
    max_retries = 5
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            database_url = os.environ.get('DATABASE_URL')
            
            if database_url:
                # For Render.com
                conn = psycopg2.connect(database_url, sslmode='require')
                logger.info("Connected to database via DATABASE_URL")
                return conn
            else:
                # Local development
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
            logger.warning(f"Database connection attempt {retry_count + 1} failed: {e}")
            retry_count += 1
            if retry_count < max_retries:
                time.sleep(2)
    
    return None

def init_database():
    """Initialize database with tables and sample data only if needed"""
    
    logger.info("Initializing PostgreSQL database...")
    
    try:
        conn = get_db_connection()
        if conn is None:
            raise Exception("Could not connect to database after multiple retries")
        
        cursor = conn.cursor()
        
        # Check if districts table exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'districts'
            )
        """)
        table_exists = cursor.fetchone()[0]
        
        if not table_exists:
            logger.info("Creating tables...")
            
            # Create districts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS districts (
                    id SERIAL PRIMARY KEY,
                    district_name TEXT UNIQUE NOT NULL
                )
            ''')
            
            # Create offices table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS offices (
                    id SERIAL PRIMARY KEY,
                    district_id INTEGER NOT NULL REFERENCES districts(id) ON DELETE CASCADE,
                    office_name TEXT NOT NULL,
                    latitude DOUBLE PRECISION NOT NULL,
                    longitude DOUBLE PRECISION NOT NULL,
                    address TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            logger.info("Tables created successfully")
        else:
            logger.info("Tables already exist")
        
        # Check if we already have data
        cursor.execute('SELECT COUNT(*) FROM districts')
        district_count = cursor.fetchone()[0]
        
        # Only insert sample data if no districts exist
        if district_count == 0:
            logger.info("No existing data found. Inserting sample data...")
            
            # Insert sample districts of Kerala
            kerala_districts = [
                'Thiruvananthapuram', 'Kollam', 'Pathanamthitta', 'Alappuzha', 'Kottayam',
                'Idukki', 'Ernakulam', 'Thrissur', 'Palakkad', 'Malappuram', 'Kozhikode',
                'Wayanad', 'Kannur', 'Kasaragod'
            ]
            
            for district in kerala_districts:
                try:
                    cursor.execute('INSERT INTO districts (district_name) VALUES (%s)', (district,))
                    logger.info(f"Added district: {district}")
                except psycopg2.errors.UniqueViolation:
                    logger.info(f"District already exists: {district}")
                    conn.rollback()
            
            conn.commit()
            
            # Get district IDs mapping
            cursor.execute('SELECT id, district_name FROM districts')
            districts_map = {row[1]: row[0] for row in cursor.fetchall()}
            
            # Insert sample offices
            sample_offices = [
                ('Thiruvananthapuram', 'District Collector Office', 8.5241, 76.9366, 'Civil Station, Kudappanakunnu, Thiruvananthapuram'),
                ('Thiruvananthapuram', 'Kerala Secretariat', 8.5069, 76.9566, 'Government Secretariat, Thiruvananthapuram'),
                ('Thiruvananthapuram', 'Museum & Zoo Office', 8.5083, 76.9558, 'Museum Road, Thiruvananthapuram'),
                ('Kottayam', 'Kottayam District Collector Office', 9.5916, 76.5222, 'Collectorate, Kottayam'),
                ('Ernakulam', 'Ernakulam District Collector Office', 9.9816, 76.2999, 'Civil Station, Kakkanad, Kochi'),
                ('Ernakulam', 'Kochi Corporation', 9.9312, 76.2673, 'Park Avenue, Kochi'),
                ('Ernakulam', 'GCDA Office', 9.9870, 76.2824, 'Marine Drive, Kochi'),
                ('Kozhikode', 'Kozhikode District Collector Office', 11.2588, 75.7804, 'Civil Station, Kozhikode'),
                ('Kozhikode', 'Kozhikode Beach Office', 11.2561, 75.7697, 'Beach Road, Kozhikode'),
                ('Pathanamthitta', 'Pathanamthitta District Office', 9.2648, 76.7870, 'Collectorate, Pathanamthitta'),
                ('Palakkad', 'Palakkad District Office', 10.7867, 76.6548, 'Civil Station, Palakkad'),
                ('Kannur', 'Kannur District Collector Office', 11.8745, 75.3704, 'Civil Station, Kannur'),
                ('Malappuram', 'Malappuram District Office', 11.0410, 76.0816, 'Up Hill, Malappuram'),
                ('Alappuzha', 'Alappuzha District Office', 9.4906, 76.3264, 'Civil Station, Alappuzha'),
                ('Kollam', 'Kollam District Office', 8.8856, 76.5847, 'Civil Station, Kollam'),
                ('Idukki', 'Idukki District Office', 9.8496, 76.9671, 'Collectorate, Painavu, Idukki'),
                ('Thrissur', 'Thrissur District Office', 10.5276, 76.2144, 'Civil Station, Ayyanthole, Thrissur'),
                ('Wayanad', 'Wayanad District Office', 11.6139, 76.0827, 'Civil Station, Kalpetta, Wayanad'),
                ('Kasaragod', 'Kasaragod District Office', 12.4997, 74.9867, 'Civil Station, Kasaragod')
            ]
            
            for office in sample_offices:
                district_id = districts_map.get(office[0])
                if district_id:
                    try:
                        cursor.execute('''
                            INSERT INTO offices (district_id, office_name, latitude, longitude, address)
                            VALUES (%s, %s, %s, %s, %s)
                        ''', (district_id, office[1], office[2], office[3], office[4]))
                        logger.info(f"Added office: {office[1]}")
                    except Exception as e:
                        logger.error(f"Error adding office {office[1]}: {e}")
            
            conn.commit()
            logger.info("Sample data inserted successfully!")
        else:
            logger.info(f"Database already contains {district_count} districts. Skipping sample data insertion.")
        
        # Verify data
        cursor.execute('SELECT COUNT(*) FROM districts')
        district_count = cursor.fetchone()[0]
        cursor.execute('SELECT COUNT(*) FROM offices')
        office_count = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        logger.info(f"Database ready! Districts: {district_count}, Offices: {office_count}")
        return True
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise

if __name__ == '__main__':
    init_database()
