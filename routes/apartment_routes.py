from flask import Blueprint, render_template, request, redirect, url_for, flash
from auth import login_required
from database import get_db_connection

apartment_bp = Blueprint('apartments', __name__, url_prefix='/apartments')

@apartment_bp.route('/')
@login_required
def list_apartments():
    """Daire listesi"""
    conn = get_db_connection()
    apartments = conn.execute('''
        SELECT a.*, r.full_name as resident_name
        FROM apartments a
        LEFT JOIN residents r ON a.id = r.apartment_id AND r.is_active = 1
        ORDER BY a.block, a.floor, a.number
    ''').fetchall()
    conn.close()
    return render_template('apartments/list.html', apartments=apartments)

@apartment_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_apartment():
    """Yeni daire ekle"""
    if request.method == 'POST':
        block = request.form.get('block')
        floor = request.form.get('floor')
        number = request.form.get('number')
        type_ = request.form.get('type')
        area_sqm = request.form.get('area_sqm')
        dues_coefficient = request.form.get('dues_coefficient', 1.0)
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO apartments (block, floor, number, type, area_sqm, dues_coefficient)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (block, floor, number, type_, area_sqm, dues_coefficient))
        conn.commit()
        conn.close()
        
        flash('Daire başarıyla eklendi!', 'success')
        return redirect(url_for('apartments.list_apartments'))
    
    return render_template('apartments/add.html')

@apartment_bp.route('/edit/<int:apartment_id>', methods=['GET', 'POST'])
@login_required
def edit_apartment(apartment_id):
    """Daire bilgilerini düzenle"""
    conn = get_db_connection()
    
    if request.method == 'POST':
        block = request.form.get('block')
        floor = request.form.get('floor')
        number = request.form.get('number')
        type_ = request.form.get('type')
        area_sqm = request.form.get('area_sqm')
        dues_coefficient = request.form.get('dues_coefficient', 1.0)
        
        conn.execute('''
            UPDATE apartments 
            SET block = ?, floor = ?, number = ?, type = ?, area_sqm = ?, dues_coefficient = ?
            WHERE id = ?
        ''', (block, floor, number, type_, area_sqm, dues_coefficient, apartment_id))
        conn.commit()
        conn.close()
        
        flash('Daire bilgileri güncellendi!', 'success')
        return redirect(url_for('apartments.list_apartments'))
    
    apartment = conn.execute('SELECT * FROM apartments WHERE id = ?', (apartment_id,)).fetchone()
    conn.close()
    
    return render_template('apartments/edit.html', apartment=apartment)

@apartment_bp.route('/delete/<int:apartment_id>', methods=['POST'])
@login_required
def delete_apartment(apartment_id):
    """Daire kaydını sil"""
    conn = get_db_connection()
    
    # Dairede sakin var mı kontrol et
    resident = conn.execute('SELECT id FROM residents WHERE apartment_id = ?', (apartment_id,)).fetchone()
    if resident:
        flash('Bu dairede kayıtlı sakin bulunmaktadır. Önce sakin kaydını silin.', 'danger')
    else:
        conn.execute('DELETE FROM apartments WHERE id = ?', (apartment_id,))
        conn.commit()
        flash('Daire kaydı silindi!', 'success')
    
    conn.close()
    return redirect(url_for('apartments.list_apartments'))
