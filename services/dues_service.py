from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from database import get_db_connection
from config import Config

def calculate_late_fee(amount, due_date, payment_date=None):
    """Gecikme cezası hesapla - 25. günden sonra uygulanır"""
    if payment_date is None:
        payment_date = datetime.now().date()
    elif isinstance(payment_date, str):
        payment_date = datetime.strptime(payment_date, '%Y-%m-%d').date()
    
    if isinstance(due_date, str):
        due_date = datetime.strptime(due_date, '%Y-%m-%d').date()
    
    # 25. gün veya öncesi - gecikme yok
    if payment_date <= due_date:
        return 0
    
    # Geç ödenen gün sayısı (25. günden sonra)
    days_late = (payment_date - due_date).days
    
    # Aylık gecikme oranı
    monthly_rate = Config.DEFAULT_LATE_FEE_RATE
    
    # Günlük oran hesapla (basitleştirilmiş)
    daily_rate = monthly_rate / 30
    
    # Gecikme cezası
    late_fee = amount * daily_rate * days_late
    
    return round(late_fee, 2)

def generate_monthly_dues(month, year, base_amount):
    """Tüm daireler için aylık aidat oluştur"""
    conn = get_db_connection()
    
    # Son ödeme tarihini hesapla
    due_date = datetime(year, month, Config.DUES_DUE_DAY).date()
    
    # Tüm daireleri getir
    apartments = conn.execute('SELECT * FROM apartments').fetchall()
    
    created_count = 0
    for apartment in apartments:
        # Bu ay için aidat zaten oluşturulmuş mu kontrol et
        existing = conn.execute(
            'SELECT id FROM dues WHERE apartment_id = ? AND month = ? AND year = ?',
            (apartment['id'], month, year)
        ).fetchone()
        
        if existing is None:
            # Daire katsayısına göre aidat hesapla
            amount = base_amount * apartment['dues_coefficient']
            
            conn.execute('''
                INSERT INTO dues (apartment_id, month, year, amount, due_date, status)
                VALUES (?, ?, ?, ?, ?, 'unpaid')
            ''', (apartment['id'], month, year, amount, due_date))
            created_count += 1
    
    conn.commit()
    conn.close()
    
    return created_count

def record_payment(dues_id, paid_amount, payment_date=None):
    """Aidat ödemesi kaydet ve gelir olarak kaydet"""
    if payment_date is None:
        payment_date = datetime.now().date()
    elif isinstance(payment_date, str):
        payment_date = datetime.strptime(payment_date, '%Y-%m-%d').date()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Aidat kaydını getir
    dues = cursor.execute('SELECT * FROM dues WHERE id = ?', (dues_id,)).fetchone()
    
    if dues is None:
        conn.close()
        return False
    
    # Daire bilgisini getir
    apartment = cursor.execute('SELECT * FROM apartments WHERE id = ?', (dues['apartment_id'],)).fetchone()
    
    # Sakin bilgisini getir
    resident = cursor.execute(
        'SELECT full_name FROM residents WHERE apartment_id = ? AND is_active = 1',
        (dues['apartment_id'],)
    ).fetchone()
    
    # Gecikme cezası hesapla
    late_fee = calculate_late_fee(dues['amount'], dues['due_date'], payment_date)
    
    # Toplam ödenen tutar
    total_paid = dues['paid_amount'] + paid_amount
    
    # Durum güncelle
    status = 'paid' if total_paid >= (dues['amount'] + late_fee) else 'partial'
    
    # Aidat kaydını güncelle
    cursor.execute('''
        UPDATE dues 
        SET paid_amount = ?, payment_date = ?, late_fee = ?, status = ?
        WHERE id = ?
    ''', (total_paid, payment_date, late_fee, status, dues_id))
    
    # Gelir kaydı oluştur
    month_names = {
        1: 'Ocak', 2: 'Şubat', 3: 'Mart', 4: 'Nisan',
        5: 'Mayıs', 6: 'Haziran', 7: 'Temmuz', 8: 'Ağustos',
        9: 'Eylül', 10: 'Ekim', 11: 'Kasım', 12: 'Aralık'
    }
    
    # Daire tanımı
    apartment_desc = f"{apartment['block'] or ''}-{apartment['floor'] or ''}/{apartment['number']}"
    resident_name = resident['full_name'] if resident else 'Bilinmiyor'
    
    # Gelir açıklaması
    description = f"Aidat Ödemesi - {month_names[dues['month']]} {dues['year']} - Daire: {apartment_desc} - {resident_name}"
    
    cursor.execute('''
        INSERT INTO income (category, description, amount, income_date)
        VALUES (?, ?, ?, ?)
    ''', ('Aidat', description, paid_amount, payment_date))
    
    conn.commit()
    conn.close()
    
    return True

def get_apartment_balance(apartment_id):
    """Daire borç/alacak durumunu hesapla"""
    conn = get_db_connection()
    
    dues_list = conn.execute(
        'SELECT * FROM dues WHERE apartment_id = ? ORDER BY year, month',
        (apartment_id,)
    ).fetchall()
    
    conn.close()
    
    total_debt = 0
    total_paid = 0
    unpaid_count = 0
    
    for dues in dues_list:
        total_amount = dues['amount'] + dues['late_fee']
        total_debt += total_amount
        total_paid += dues['paid_amount']
        
        if dues['status'] != 'paid':
            unpaid_count += 1
    
    balance = total_paid - total_debt
    
    return {
        'total_debt': total_debt,
        'total_paid': total_paid,
        'balance': balance,
        'unpaid_count': unpaid_count
    }

def get_all_debtors():
    """Tüm borçlu daireleri listele"""
    conn = get_db_connection()
    
    apartments = conn.execute('SELECT * FROM apartments').fetchall()
    debtors = []
    
    for apartment in apartments:
        balance = get_apartment_balance(apartment['id'])
        
        if balance['balance'] < 0:  # Borçlu
            # Daire sakinini getir
            resident = conn.execute(
                'SELECT full_name, phone FROM residents WHERE apartment_id = ? AND is_active = 1',
                (apartment['id'],)
            ).fetchone()
            
            debtors.append({
                'apartment': apartment,
                'resident': resident,
                'debt_amount': abs(balance['balance']),
                'unpaid_count': balance['unpaid_count']
            })
    
    conn.close()
    
    # Borç miktarına göre sırala
    debtors.sort(key=lambda x: x['debt_amount'], reverse=True)
    
    return debtors

def update_all_late_fees():
    """Tüm ödenmemiş aidatların gecikme cezalarını güncelle"""
    conn = get_db_connection()
    
    unpaid_dues = conn.execute(
        "SELECT * FROM dues WHERE status != 'paid'"
    ).fetchall()
    
    updated_count = 0
    for dues in unpaid_dues:
        late_fee = calculate_late_fee(dues['amount'], dues['due_date'])
        
        if late_fee != dues['late_fee']:
            conn.execute(
                'UPDATE dues SET late_fee = ? WHERE id = ?',
                (late_fee, dues['id'])
            )
            updated_count += 1
    
    conn.commit()
    conn.close()
    
    return updated_count
