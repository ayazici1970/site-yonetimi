from flask import Flask, render_template, redirect, url_for
from config import Config
from database import init_database, create_default_admin
from auth import login_required, get_current_user
import os

# Flask uygulaması oluştur
app = Flask(__name__)
app.config.from_object(Config)

# Blueprint'leri import et
from routes.auth_routes import auth_bp
from routes.resident_routes import resident_bp
from routes.apartment_routes import apartment_bp
from routes.dues_routes import dues_bp
from routes.finance_routes import finance_bp
from routes.report_routes import report_bp
from routes.announcement_routes import announcement_bp
from routes.request_routes import request_bp
from routes.payment_plan_routes import payment_plan_bp
from routes.users_routes import users_bp
from routes.map_routes import map_bp

# Blueprint'leri kaydet
app.register_blueprint(auth_bp)
app.register_blueprint(resident_bp)
app.register_blueprint(apartment_bp)
app.register_blueprint(dues_bp)
app.register_blueprint(finance_bp)
app.register_blueprint(report_bp)
app.register_blueprint(announcement_bp)
app.register_blueprint(request_bp)
app.register_blueprint(payment_plan_bp)
app.register_blueprint(users_bp)
app.register_blueprint(map_bp)

# Context processor - tüm template'lerde kullanılabilir değişkenler
@app.context_processor
def inject_user():
    return dict(current_user=get_current_user())

# Ana sayfa - Dashboard
@app.route('/')
@login_required
def dashboard():
    """Ana dashboard sayfası"""
    from database import get_db_connection
    from services.dues_service import get_all_debtors
    from datetime import datetime
    
    conn = get_db_connection()
    
    # İstatistikler
    total_apartments = conn.execute('SELECT COUNT(*) as count FROM apartments').fetchone()['count']
    total_residents = conn.execute('SELECT COUNT(*) as count FROM residents WHERE is_active = 1').fetchone()['count']
    
    # Bu ay için finansal özet
    current_month = datetime.now().month
    current_year = datetime.now().year
    
    # Bu ayın gelirleri (income tablosu)
    monthly_income_from_table = conn.execute('''
        SELECT SUM(amount) as total FROM income
        WHERE strftime('%m', income_date) = ? AND strftime('%Y', income_date) = ?
    ''', (f'{current_month:02d}', str(current_year))).fetchone()['total'] or 0
    
    # Bu ayın ödenen aidatları (dues tablosu - income'da olmayan eski kayıtlar için)
    monthly_dues_only = conn.execute('''
        SELECT SUM(paid_amount) as total FROM dues d
        WHERE d.month = ? AND d.year = ? AND d.status = 'paid' AND d.paid_amount > 0
        AND NOT EXISTS (
            SELECT 1 FROM income i 
            WHERE i.category = 'Aidat' 
            AND strftime('%m', i.income_date) = ? 
            AND strftime('%Y', i.income_date) = ?
            AND i.description LIKE '%' || (SELECT a.block || '-' || a.floor || '/' || a.number FROM apartments a WHERE a.id = d.apartment_id) || '%'
        )
    ''', (current_month, current_year, f'{current_month:02d}', str(current_year))).fetchone()['total'] or 0
    
    monthly_income = monthly_income_from_table + monthly_dues_only
    
    # Bu ayın giderleri
    monthly_expense = conn.execute('''
        SELECT SUM(amount) as total FROM expenses
        WHERE strftime('%m', expense_date) = ? AND strftime('%Y', expense_date) = ?
    ''', (f'{current_month:02d}', str(current_year))).fetchone()['total'] or 0
    
    # Kümülatif bakiye hesaplama (tüm zamanlar)
    # Tüm zamanların geliri (income tablosu)
    cumulative_income_from_table = conn.execute('''
        SELECT SUM(amount) as total FROM income
    ''').fetchone()['total'] or 0
    
    # Ödenen aidatlar (income'da olmayan eski kayıtlar için)
    cumulative_dues_only = conn.execute('''
        SELECT SUM(paid_amount) as total FROM dues d
        WHERE d.status = 'paid' AND d.paid_amount > 0
        AND NOT EXISTS (
            SELECT 1 FROM income i 
            WHERE i.category = 'Aidat'
            AND strftime('%Y', i.income_date) = CAST(d.year AS TEXT)
            AND strftime('%m', i.income_date) = printf('%02d', d.month)
            AND i.description LIKE '%' || (SELECT a.block || '-' || a.floor || '/' || a.number FROM apartments a WHERE a.id = d.apartment_id) || '%'
        )
    ''').fetchone()['total'] or 0
    
    cumulative_income = cumulative_income_from_table + cumulative_dues_only
    
    # Tüm zamanların gideri
    cumulative_expense = conn.execute('''
        SELECT SUM(amount) as total FROM expenses
    ''').fetchone()['total'] or 0
    
    # Toplam kümülatif bakiye
    cumulative_balance = cumulative_income - cumulative_expense
    
    # Ödenmemiş aidat sayısı
    unpaid_dues = conn.execute('''
        SELECT COUNT(*) as count FROM dues WHERE status != 'paid'
    ''').fetchone()['count']
    
    # Açık talepler
    open_requests = conn.execute('''
        SELECT COUNT(*) as count FROM requests WHERE status = 'open' OR status = 'in_progress'
    ''').fetchone()['count']
    
    # Son duyurular
    recent_announcements = conn.execute('''
        SELECT * FROM announcements WHERE is_active = 1
        ORDER BY created_at DESC LIMIT 3
    ''').fetchall()
    
    # Son talepler
    recent_requests = conn.execute('''
        SELECT r.*, res.full_name as resident_name
        FROM requests r
        LEFT JOIN residents res ON r.resident_id = res.id
        ORDER BY r.created_at DESC LIMIT 5
    ''').fetchall()
    
    conn.close()
    
    # Borçlu sayısı
    debtors = get_all_debtors()
    debtor_count = len(debtors)
    
    return render_template('dashboard.html',
                         total_apartments=total_apartments,
                         total_residents=total_residents,
                         monthly_income=monthly_income,
                         monthly_expense=monthly_expense,
                         monthly_balance=monthly_income - monthly_expense,
                         cumulative_income=cumulative_income,
                         cumulative_expense=cumulative_expense,
                         cumulative_balance=cumulative_balance,
                         unpaid_dues=unpaid_dues,
                         debtor_count=debtor_count,
                         open_requests=open_requests,
                         recent_announcements=recent_announcements,
                         recent_requests=recent_requests,
                         current_month=current_month,
                         current_year=current_year)

# Hata sayfaları
@app.errorhandler(404)
def not_found(error):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('errors/500.html'), 500

if __name__ == '__main__':
    # Veritabanını başlat
    if not os.path.exists(Config.DATABASE_PATH):
        print("Veritabanı oluşturuluyor...")
        init_database()
        create_default_admin()
    
    # Uygulamayı çalıştır
    print(f"\n{'='*60}")
    print(f"🏢 {Config.APP_NAME}")
    print(f"{'='*60}")
    print(f"🌐 Uygulama çalışıyor: http://localhost:5001")
    print(f"👤 Varsayılan kullanıcı: admin")
    print(f"🔑 Varsayılan şifre: admin123")
    print(f"{'='*60}\n")
    
    app.run(debug=True, host='0.0.0.0', port=5001)
