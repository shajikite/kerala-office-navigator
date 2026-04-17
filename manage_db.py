import psycopg2
import os
import sys
from urllib.parse import urlparse

def get_db_connection():
    """Get PostgreSQL database connection"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        
        if database_url:
            conn = psycopg2.connect(database_url, sslmode='require')
        else:
            conn = psycopg2.connect(
                host=os.environ.get('DB_HOST', 'localhost'),
                database=os.environ.get('DB_NAME', 'kerala_offices'),
                user=os.environ.get('DB_USER', 'postgres'),
                password=os.environ.get('DB_PASSWORD', 'postgres'),
                port=os.environ.get('DB_PORT', '5432')
            )
        
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        return None

def show_stats():
    """Show database statistics"""
    conn = get_db_connection()
    if not conn:
        return
    
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM districts')
    district_count = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM offices')
    office_count = cursor.fetchone()[0]
    
    print(f"\n📊 Database Statistics:")
    print(f"  Districts: {district_count}")
    print(f"  Offices: {office_count}")
    
    cursor.execute('''
        SELECT d.district_name, COUNT(*) 
        FROM offices o 
        JOIN districts d ON o.district_id = d.id 
        GROUP BY d.district_name 
        ORDER BY d.district_name
    ''')
    print(f"\n  Offices per district:")
    for row in cursor.fetchall():
        print(f"    - {row[0]}: {row[1]} offices")
    
    cursor.close()
    conn.close()

def list_offices():
    """List all offices"""
    conn = get_db_connection()
    if not conn:
        return
    
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT o.id, o.office_name, o.latitude, o.longitude, d.district_name
        FROM offices o
        JOIN districts d ON o.district_id = d.id
        ORDER BY d.district_name, o.office_name
    ''')
    
    print(f"\n📋 All Offices:")
    print("-" * 80)
    for row in cursor.fetchall():
        print(f"ID: {row[0]} | {row[4]} | {row[1]} | {row[2]}, {row[3]}")
    
    cursor.close()
    conn.close()

def reset_database():
    """Reset database (delete all data and reinitialize)"""
    confirm = input("⚠️  This will delete ALL data. Are you sure? (yes/no): ")
    if confirm.lower() == 'yes':
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute('DROP TABLE IF EXISTS offices CASCADE')
            cursor.execute('DROP TABLE IF EXISTS districts CASCADE')
            conn.commit()
            cursor.close()
            conn.close()
            print("Database tables dropped.")
        
        # Reinitialize
        from init_db import init_database
        init_database()
        print("Database reinitialized with sample data.")

def main():
    if len(sys.argv) < 2:
        print("Usage: python manage_db.py [stats|list|reset]")
        return
    
    command = sys.argv[1]
    
    if command == 'stats':
        show_stats()
    elif command == 'list':
        list_offices()
    elif command == 'reset':
        reset_database()
    else:
        print(f"Unknown command: {command}")

if __name__ == '__main__':
    main()
