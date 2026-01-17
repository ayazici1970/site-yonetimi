from flask import Blueprint, render_template, request, redirect, url_for, flash
from auth import login_required
from database import get_db_connection

resident_bp = Blueprint('residents', __name__, url_prefix='/residents')

@resident_bp.route('/')
@login_required
def list_residents():
    """Site sakinleri listesi"""
    conn = get_db_connection()
    residents = conn.execute('''
        SELECT r.*, a.block, a.floor, a.number
        FROM residents r
        LEFT JOIN apartments a ON r.apartment_id = a.id
        ORDER BY r.is_active DESC, r.full_name
    ''').fetchall()
    conn.close()
    return render_template('residents/list.html', residents=residents)

@resident_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_resident():
    """Yeni sakin ekle"""
    if request.method == 'POST':
        apartment_id = request.form.get('apartment_id') or None
        full_name = request.form.get('full_name')
        tc_no = request.form.get('tc_no')
        phone = request.form.get('phone')
        email = request.form.get('email')
        vehicle_plate = request.form.get('vehicle_plate')
        emergency_contact = request.form.get('emergency_contact')
        emergency_phone = request.form.get('emergency_phone')
        is_active = request.form.get('is_active') == 'on'
        move_in_date = request.form.get('move_in_date') or None
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO residents 
            (apartment_id, full_name, tc_no, phone, email, vehicle_plate, 
             emergency_contact, emergency_phone, is_active, move_in_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (apartment_id, full_name, tc_no, phone, email, vehicle_plate,
              emergency_contact, emergency_phone, is_active, move_in_date))
        conn.commit()
        conn.close()
        
        flash('Site sakini başarıyla eklendi!', 'success')
        return redirect(url_for('residents.list_residents'))
    
    # Daire listesini getir
    conn = get_db_connection()
    apartments = conn.execute('SELECT * FROM apartments ORDER BY block, floor, number').fetchall()
    conn.close()
    
    return render_template('residents/add.html', apartments=apartments)

@resident_bp.route('/edit/<int:resident_id>', methods=['GET', 'POST'])
@login_required
def edit_resident(resident_id):
    """Sakin bilgilerini düzenle"""
    conn = get_db_connection()
    
    if request.method == 'POST':
        apartment_id = request.form.get('apartment_id') or None
        full_name = request.form.get('full_name')
        tc_no = request.form.get('tc_no')
        phone = request.form.get('phone')
        email = request.form.get('email')
        vehicle_plate = request.form.get('vehicle_plate')
        emergency_contact = request.form.get('emergency_contact')
        emergency_phone = request.form.get('emergency_phone')
        is_active = request.form.get('is_active') == 'on'
        move_in_date = request.form.get('move_in_date') or None
        move_out_date = request.form.get('move_out_date') or None
        
        conn.execute('''
            UPDATE residents 
            SET apartment_id = ?, full_name = ?, tc_no = ?, phone = ?, email = ?,
                vehicle_plate = ?, emergency_contact = ?, emergency_phone = ?,
                is_active = ?, move_in_date = ?, move_out_date = ?
            WHERE id = ?
        ''', (apartment_id, full_name, tc_no, phone, email, vehicle_plate,
              emergency_contact, emergency_phone, is_active, move_in_date, 
              move_out_date, resident_id))
        conn.commit()
        conn.close()
        
        flash('Sakin bilgileri güncellendi!', 'success')
        return redirect(url_for('residents.list_residents'))
    
    resident = conn.execute('SELECT * FROM residents WHERE id = ?', (resident_id,)).fetchone()
    apartments = conn.execute('SELECT * FROM apartments ORDER BY block, floor, number').fetchall()
    conn.close()
    
    return render_template('residents/edit.html', resident=resident, apartments=apartments)

@resident_bp.route('/delete/<int:resident_id>', methods=['POST'])
@login_required
def delete_resident(resident_id):
    """Sakin kaydını sil"""
    conn = get_db_connection()
    conn.execute('DELETE FROM residents WHERE id = ?', (resident_id,))
    conn.commit()
    conn.close()
    
    flash('Sakin kaydı silindi!', 'success')
    return redirect(url_for('residents.list_residents'))
