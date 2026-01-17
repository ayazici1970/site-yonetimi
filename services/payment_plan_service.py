from datetime import datetime
from database import get_db_connection
from config import Config

def create_annual_plan(year, base_amount, user_id):
    """Yıllık ödeme planı oluştur ve tüm aylar için aidat oluştur"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Aynı yıl için plan var mı kontrol et
        existing = cursor.execute(
            'SELECT id FROM payment_plans WHERE year = ?',
            (year,)
        ).fetchone()
        
        if existing:
            conn.close()
            return {'success': False, 'error': f'{year} yılı için zaten bir plan mevcut!'}
        
        # Ödeme planını oluştur
        cursor.execute('''
            INSERT INTO payment_plans (year, base_amount, created_by, status)
            VALUES (?, ?, ?, 'active')
        ''', (year, base_amount, user_id))
        
        plan_id = cursor.lastrowid
        
        # Tüm daireleri getir
        apartments = cursor.execute('SELECT * FROM apartments').fetchall()
        
        if not apartments:
            conn.rollback()
            conn.close()
            return {'success': False, 'error': 'Sistemde kayıtlı daire bulunmuyor!'}
        
        # 12 ay için aidat oluştur
        created_count = 0
        for month in range(1, 13):  # Ocak-Aralık
            # Son ödeme tarihini hesapla (her ayın 25'i)
            due_date = datetime(year, month, Config.DUES_DUE_DAY).date()
            
            for apartment in apartments:
                # Daire katsayısına göre aidat hesapla
                amount = base_amount * apartment['dues_coefficient']
                
                # Aidat kaydını oluştur
                cursor.execute('''
                    INSERT INTO dues (apartment_id, month, year, amount, due_date, status)
                    VALUES (?, ?, ?, ?, ?, 'unpaid')
                ''', (apartment['id'], month, year, amount, due_date))
                created_count += 1
        
        conn.commit()
        conn.close()
        
        return {
            'success': True,
            'plan_id': plan_id,
            'apartments_count': len(apartments),
            'dues_created': created_count
        }
        
    except Exception as e:
        conn.rollback()
        conn.close()
        return {'success': False, 'error': str(e)}

def get_plan_by_year(year):
    """Belirli bir yıl için planı getir"""
    conn = get_db_connection()
    plan = conn.execute(
        'SELECT * FROM payment_plans WHERE year = ?',
        (year,)
    ).fetchone()
    conn.close()
    return plan

def get_all_plans():
    """Tüm ödeme planlarını listele"""
    conn = get_db_connection()
    plans = conn.execute('''
        SELECT pp.*, u.full_name as creator_name
        FROM payment_plans pp
        LEFT JOIN users u ON pp.created_by = u.id
        ORDER BY pp.year DESC
    ''').fetchall()
    conn.close()
    return plans

def get_plan_details(plan_id):
    """Plan detaylarını ve istatistiklerini getir"""
    conn = get_db_connection()
    
    # Plan bilgisi
    plan = conn.execute(
        'SELECT * FROM payment_plans WHERE id = ?',
        (plan_id,)
    ).fetchone()
    
    if not plan:
        conn.close()
        return None
    
    # Bu plana ait aidatlar
    dues_stats = conn.execute('''
        SELECT 
            COUNT(*) as total_dues,
            SUM(amount) as total_amount,
            SUM(paid_amount) as total_paid,
            SUM(late_fee) as total_late_fees,
            SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END) as paid_count,
            SUM(CASE WHEN status = 'unpaid' THEN 1 ELSE 0 END) as unpaid_count,
            SUM(CASE WHEN status = 'partial' THEN 1 ELSE 0 END) as partial_count
        FROM dues
        WHERE year = ?
    ''', (plan['year'],)).fetchone()
    
    # Aylık dağılım
    monthly_breakdown = conn.execute('''
        SELECT 
            month,
            COUNT(*) as apartment_count,
            SUM(amount) as month_total,
            SUM(paid_amount) as month_paid,
            SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END) as paid_count
        FROM dues
        WHERE year = ?
        GROUP BY month
        ORDER BY month
    ''', (plan['year'],)).fetchall()
    
    conn.close()
    
    return {
        'plan': plan,
        'stats': dues_stats,
        'monthly_breakdown': monthly_breakdown
    }

def delete_plan(plan_id):
    """Ödeme planını ve ilişkili aidatları sil"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Plan bilgisini al
        plan = cursor.execute(
            'SELECT year FROM payment_plans WHERE id = ?',
            (plan_id,)
        ).fetchone()
        
        if not plan:
            conn.close()
            return {'success': False, 'error': 'Plan bulunamadı!'}
        
        # İlişkili aidatları sil
        cursor.execute('DELETE FROM dues WHERE year = ?', (plan['year'],))
        deleted_dues = cursor.rowcount
        
        # Planı sil
        cursor.execute('DELETE FROM payment_plans WHERE id = ?', (plan_id,))
        
        conn.commit()
        conn.close()
        
        return {
            'success': True,
            'deleted_dues': deleted_dues
        }
        
    except Exception as e:
        conn.rollback()
        conn.close()
        return {'success': False, 'error': str(e)}

def get_plan_statistics():
    """Genel plan istatistikleri"""
    conn = get_db_connection()
    
    stats = conn.execute('''
        SELECT 
            COUNT(*) as total_plans,
            SUM(CASE WHEN status = 'active' THEN 1 ELSE 0 END) as active_plans,
            MIN(year) as first_year,
            MAX(year) as last_year
        FROM payment_plans
    ''').fetchone()
    
    conn.close()
    return stats
