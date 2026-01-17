import sqlite3
from datetime import datetime
from config import Config

def get_db_connection():
    """Veritabanı bağlantısı oluştur"""
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """Veritabanı tablolarını oluştur"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Users tablosu
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Apartments tablosu
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS apartments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            block TEXT,
            floor INTEGER,
            number TEXT NOT NULL,
            type TEXT,
            area_sqm REAL,
            dues_coefficient REAL DEFAULT 1.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Residents tablosu
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS residents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            apartment_id INTEGER,
            full_name TEXT NOT NULL,
            tc_no TEXT,
            phone TEXT,
            email TEXT,
            vehicle_plate TEXT,
            emergency_contact TEXT,
            emergency_phone TEXT,
            is_active BOOLEAN DEFAULT 1,
            move_in_date DATE,
            move_out_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (apartment_id) REFERENCES apartments(id)
        )
    ''')
    
    # Dues tablosu (Aidat)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS dues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            apartment_id INTEGER NOT NULL,
            month INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL,
            paid_amount REAL DEFAULT 0,
            due_date DATE,
            payment_date DATE,
            late_fee REAL DEFAULT 0,
            status TEXT DEFAULT 'unpaid',
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (apartment_id) REFERENCES apartments(id)
        )
    ''')
    
    # Income tablosu (Gelir)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS income (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT,
            income_date DATE NOT NULL,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users(id)
        )
    ''')
    
    # Expenses tablosu (Gider)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            subcategory TEXT,
            amount REAL NOT NULL,
            description TEXT,
            expense_date DATE NOT NULL,
            invoice_no TEXT,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users(id)
        )
    ''')
    
    # Announcements tablosu (Duyurular)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            created_by INTEGER,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users(id)
        )
    ''')
    
    # Requests tablosu (Talepler/Şikayetler)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resident_id INTEGER,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT DEFAULT 'open',
            priority TEXT DEFAULT 'normal',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            resolved_by INTEGER,
            resolution_notes TEXT,
            FOREIGN KEY (resident_id) REFERENCES residents(id),
            FOREIGN KEY (resolved_by) REFERENCES users(id)
        )
    ''')
    
    # Payment Plans tablosu (Yıllık Ödeme Planları)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS payment_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE,
            base_amount REAL NOT NULL,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'active',
            notes TEXT,
            FOREIGN KEY (created_by) REFERENCES users(id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✓ Veritabanı tabloları başarıyla oluşturuldu!")

def create_default_admin():
    """Varsayılan admin kullanıcısı oluştur"""
    from werkzeug.security import generate_password_hash
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Admin kullanıcısı var mı kontrol et
    cursor.execute("SELECT id FROM users WHERE username = 'admin'")
    if cursor.fetchone() is None:
        password_hash = generate_password_hash('admin123', method='pbkdf2:sha256')
        cursor.execute('''
            INSERT INTO users (username, password_hash, full_name, role)
            VALUES (?, ?, ?, ?)
        ''', ('admin', password_hash, 'Sistem Yöneticisi', 'admin'))
        conn.commit()
        print("✓ Varsayılan admin kullanıcısı oluşturuldu (Kullanıcı: admin, Şifre: admin123)")
    
    conn.close()

if __name__ == '__main__':
    init_database()
    create_default_admin()
