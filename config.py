import os

class Config:
    """Uygulama konfigürasyon ayarları"""
    
    # Ortam tespiti
    ENV = os.environ.get('FLASK_ENV', 'development')
    DEBUG = ENV == 'development'
    
    # Temel ayarlar
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production-2024'
    
    # Veritabanı ayarları
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    DATABASE_PATH = os.path.join(BASE_DIR, 'site_yonetimi.db')
    
    # Session ayarları
    SESSION_COOKIE_SECURE = ENV == 'production'  # Production'da HTTPS için True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 3600  # 1 saat
    
    # Uygulama ayarları
    APP_NAME = 'Efesitesi Yönetimi Sistemi'
    APP_VERSION = '1.1'
    ITEMS_PER_PAGE = 20
    
    # Aidat ayarları
    DEFAULT_LATE_FEE_RATE = 0.02  # %2 gecikme faizi
    DUES_DUE_DAY = 25  # Her ayın 25'i son ödeme günü
    PAYMENT_GRACE_PERIOD_START = 20  # Ödeme dönemi başlangıcı
    PAYMENT_GRACE_PERIOD_END = 25  # Gecikme cezası 25'ten sonra başlar
    
    # Dosya yükleme ayarları
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max dosya boyutu
    ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx'}
