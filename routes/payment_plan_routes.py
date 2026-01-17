from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from auth import login_required
from database import get_db_connection
from services.payment_plan_service import (
    create_annual_plan, 
    get_all_plans, 
    get_plan_details,
    delete_plan,
    get_plan_statistics
)

payment_plan_bp = Blueprint('payment_plans', __name__, url_prefix='/payment-plans')

@payment_plan_bp.route('/')
@login_required
def list_plans():
    """Ödeme planları listesi"""
    plans = get_all_plans()
    stats = get_plan_statistics()
    return render_template('payment_plans/list.html', plans=plans, stats=stats)

@payment_plan_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_plan():
    """Yeni yıllık ödeme planı oluştur"""
    if request.method == 'POST':
        year = int(request.form.get('year'))
        base_amount = float(request.form.get('base_amount'))
        notes = request.form.get('notes', '')
        
        user_id = session.get('user_id')
        
        result = create_annual_plan(year, base_amount, user_id)
        
        if result['success']:
            flash(
                f'{year} yılı için plan oluşturuldu! '
                f'{result["apartments_count"]} daire için '
                f'{result["dues_created"]} aidat kaydı oluşturuldu.',
                'success'
            )
            return redirect(url_for('payment_plans.list_plans'))
        else:
            flash(f'Hata: {result["error"]}', 'danger')
    
    # Daire sayısını al
    conn = get_db_connection()
    apartment_count = conn.execute('SELECT COUNT(*) as count FROM apartments').fetchone()['count']
    conn.close()
    
    return render_template('payment_plans/create.html', apartment_count=apartment_count)

@payment_plan_bp.route('/<int:plan_id>')
@login_required
def view_plan(plan_id):
    """Plan detaylarını görüntüle"""
    details = get_plan_details(plan_id)
    
    if not details:
        flash('Plan bulunamadı!', 'danger')
        return redirect(url_for('payment_plans.list_plans'))
    
    # Ay isimleri
    month_names = {
        1: 'Ocak', 2: 'Şubat', 3: 'Mart', 4: 'Nisan',
        5: 'Mayıs', 6: 'Haziran', 7: 'Temmuz', 8: 'Ağustos',
        9: 'Eylül', 10: 'Ekim', 11: 'Kasım', 12: 'Aralık'
    }
    
    return render_template('payment_plans/detail.html', 
                         details=details, 
                         month_names=month_names)

@payment_plan_bp.route('/<int:plan_id>/delete', methods=['POST'])
@login_required
def delete_plan_route(plan_id):
    """Ödeme planını sil"""
    result = delete_plan(plan_id)
    
    if result['success']:
        flash(
            f'Plan ve {result["deleted_dues"]} aidat kaydı silindi!',
            'success'
        )
    else:
        flash(f'Hata: {result["error"]}', 'danger')
    
    return redirect(url_for('payment_plans.list_plans'))
