from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from auth import login_required
from database import get_db_connection
from services.dues_service import generate_monthly_dues, record_payment, get_apartment_balance, get_all_debtors

dues_bp = Blueprint('dues', __name__, url_prefix='/dues')

@dues_bp.route('/')
@login_required
def list_dues():
    """Aidat listesi - yıl ve ay bazında gruplanmış"""
    month = request.args.get('month', type=int)
    year = request.args.get('year', type=int)
    
    conn = get_db_connection()
    
    if month and year:
        dues_list = conn.execute('''
            SELECT d.*, a.block, a.floor, a.number, r.full_name
            FROM dues d
            LEFT JOIN apartments a ON d.apartment_id = a.id
            LEFT JOIN residents r ON a.id = r.apartment_id AND r.is_active = 1
            WHERE d.month = ? AND d.year = ?
            ORDER BY a.block, a.floor, a.number
        ''', (month, year)).fetchall()
        grouped_dues = None
    else:
        # Tüm aidatları getir
        dues_list = conn.execute('''
            SELECT d.*, a.block, a.floor, a.number, r.full_name
            FROM dues d
            LEFT JOIN apartments a ON d.apartment_id = a.id
            LEFT JOIN residents r ON a.id = r.apartment_id AND r.is_active = 1
            ORDER BY d.year DESC, d.month DESC, a.block, a.floor, a.number
        ''').fetchall()
        
        # Yıl ve ay bazında grupla
        grouped_dues = {}
        for dues in dues_list:
            year_key = dues['year']
            month_key = dues['month']
            
            if year_key not in grouped_dues:
                grouped_dues[year_key] = {}
            
            if month_key not in grouped_dues[year_key]:
                grouped_dues[year_key][month_key] = []
            
            grouped_dues[year_key][month_key].append(dues)
    
    # Mevcut yıl ve ayları al (filtre için)
    available_periods = conn.execute('''
        SELECT DISTINCT year, month 
        FROM dues 
        ORDER BY year DESC, month DESC
    ''').fetchall()
    
    # Yıllara göre grupla (her yılın altında hangi aylar var)
    periods_by_year = {}
    for period in available_periods:
        year_key = period['year']
        month_key = period['month']
        
        if year_key not in periods_by_year:
            periods_by_year[year_key] = []
        
        periods_by_year[year_key].append(month_key)
    
    conn.close()
    
    # Ay isimleri
    month_names = {
        1: 'Ocak', 2: 'Şubat', 3: 'Mart', 4: 'Nisan',
        5: 'Mayıs', 6: 'Haziran', 7: 'Temmuz', 8: 'Ağustos',
        9: 'Eylül', 10: 'Ekim', 11: 'Kasım', 12: 'Aralık'
    }
    
    return render_template('dues/list.html', 
                         dues_list=dues_list if (month and year) else None,
                         grouped_dues=grouped_dues,
                         month=month, 
                         year=year,
                         available_periods=available_periods,
                         periods_by_year=periods_by_year,
                         month_names=month_names)

@dues_bp.route('/generate', methods=['GET', 'POST'])
@login_required
def generate_dues():
    """Aylık aidat oluştur"""
    if request.method == 'POST':
        month = int(request.form.get('month'))
        year = int(request.form.get('year'))
        base_amount = float(request.form.get('base_amount'))
        
        created_count = generate_monthly_dues(month, year, base_amount)
        
        flash(f'{created_count} daire için aidat oluşturuldu!', 'success')
        return redirect(url_for('dues.list_dues', month=month, year=year))
    
    return render_template('dues/generate.html')

@dues_bp.route('/payment/<int:dues_id>', methods=['GET', 'POST'])
@login_required
def record_dues_payment(dues_id):
    """Aidat ödemesi kaydet"""
    if request.method == 'POST':
        paid_amount = float(request.form.get('paid_amount'))
        payment_date = request.form.get('payment_date')
        
        success = record_payment(dues_id, paid_amount, payment_date)
        
        if success:
            flash('Ödeme kaydedildi!', 'success')
        else:
            flash('Ödeme kaydedilemedi!', 'danger')
        
        return redirect(url_for('dues.list_dues'))
    
    conn = get_db_connection()
    dues = conn.execute('''
        SELECT d.*, a.block, a.floor, a.number, r.full_name
        FROM dues d
        LEFT JOIN apartments a ON d.apartment_id = a.id
        LEFT JOIN residents r ON a.id = r.apartment_id AND r.is_active = 1
        WHERE d.id = ?
    ''', (dues_id,)).fetchone()
    conn.close()
    
    return render_template('dues/payment.html', dues=dues)

@dues_bp.route('/debtors')
@login_required
def list_debtors():
    """Borçlu listesi"""
    debtors = get_all_debtors()
    return render_template('dues/debtors.html', debtors=debtors)

@dues_bp.route('/apartment/<int:apartment_id>')
@login_required
def apartment_dues(apartment_id):
    """Daire aidat geçmişi"""
    conn = get_db_connection()
    
    apartment = conn.execute('SELECT * FROM apartments WHERE id = ?', (apartment_id,)).fetchone()
    dues_list = conn.execute('''
        SELECT * FROM dues WHERE apartment_id = ?
        ORDER BY year DESC, month DESC
    ''', (apartment_id,)).fetchall()
    
    conn.close()
    
    balance = get_apartment_balance(apartment_id)
    
    return render_template('dues/apartment_history.html', 
                         apartment=apartment, 
                         dues_list=dues_list,
                         balance=balance)
