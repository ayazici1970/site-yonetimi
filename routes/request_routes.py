from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from auth import login_required, admin_or_user_required
from database import get_db_connection
from datetime import datetime

request_bp = Blueprint('requests', __name__, url_prefix='/requests')

# Talep kategorileri
REQUEST_CATEGORIES = ['Bakım-Onarım', 'Temizlik', 'Güvenlik', 'Ortak Alan', 'Şikayet', 'Diğer']
PRIORITY_LEVELS = ['low', 'normal', 'high', 'urgent']
STATUS_OPTIONS = ['open', 'in_progress', 'resolved', 'closed']

@request_bp.route('/')
@login_required
def list_requests():
    """Talep/şikayet listesi"""
    status_filter = request.args.get('status', 'all')
    
    conn = get_db_connection()
    
    if status_filter == 'all':
        requests_list = conn.execute('''
            SELECT r.*, res.full_name as resident_name, u.full_name as resolved_by_name
            FROM requests r
            LEFT JOIN residents res ON r.resident_id = res.id
            LEFT JOIN users u ON r.resolved_by = u.id
            ORDER BY 
                CASE r.priority
                    WHEN 'urgent' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'normal' THEN 3
                    WHEN 'low' THEN 4
                END,
                r.created_at DESC
        ''').fetchall()
    else:
        requests_list = conn.execute('''
            SELECT r.*, res.full_name as resident_name, u.full_name as resolved_by_name
            FROM requests r
            LEFT JOIN residents res ON r.resident_id = res.id
            LEFT JOIN users u ON r.resolved_by = u.id
            WHERE r.status = ?
            ORDER BY 
                CASE r.priority
                    WHEN 'urgent' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'normal' THEN 3
                    WHEN 'low' THEN 4
                END,
                r.created_at DESC
        ''', (status_filter,)).fetchall()
    
    conn.close()
    
    return render_template('requests/list.html', 
                         requests_list=requests_list, 
                         status_filter=status_filter)

@request_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_request():
    """Yeni talep/şikayet ekle"""
    if request.method == 'POST':
        resident_id = request.form.get('resident_id') or None
        category = request.form.get('category')
        description = request.form.get('description')
        priority = request.form.get('priority', 'normal')
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO requests (resident_id, category, description, priority, status)
            VALUES (?, ?, ?, ?, 'open')
        ''', (resident_id, category, description, priority))
        conn.commit()
        conn.close()
        
        flash('Talep oluşturuldu!', 'success')
        return redirect(url_for('requests.list_requests'))
    
    conn = get_db_connection()
    residents = conn.execute('''
        SELECT r.*, a.block, a.floor, a.number
        FROM residents r
        LEFT JOIN apartments a ON r.apartment_id = a.id
        WHERE r.is_active = 1
        ORDER BY r.full_name
    ''').fetchall()
    conn.close()
    
    return render_template('requests/add.html', 
                         residents=residents,
                         categories=REQUEST_CATEGORIES,
                         priorities=PRIORITY_LEVELS)

@request_bp.route('/update/<int:request_id>', methods=['GET', 'POST'])
@login_required
@admin_or_user_required
def update_request(request_id):
    """Talep durumunu güncelle"""
    conn = get_db_connection()
    
    if request.method == 'POST':
        status = request.form.get('status')
        resolution_notes = request.form.get('resolution_notes')
        
        if status == 'resolved' or status == 'closed':
            conn.execute('''
                UPDATE requests 
                SET status = ?, resolution_notes = ?, resolved_at = ?, resolved_by = ?
                WHERE id = ?
            ''', (status, resolution_notes, datetime.now(), session['user_id'], request_id))
        else:
            conn.execute('''
                UPDATE requests 
                SET status = ?
                WHERE id = ?
            ''', (status, request_id))
        
        conn.commit()
        conn.close()
        
        flash('Talep durumu güncellendi!', 'success')
        return redirect(url_for('requests.list_requests'))
    
    req = conn.execute('''
        SELECT r.*, res.full_name as resident_name
        FROM requests r
        LEFT JOIN residents res ON r.resident_id = res.id
        WHERE r.id = ?
    ''', (request_id,)).fetchone()
    conn.close()
    
    return render_template('requests/update.html', 
                         req=req,
                         status_options=STATUS_OPTIONS)

@request_bp.route('/delete/<int:request_id>', methods=['POST'])
@login_required
@admin_or_user_required
def delete_request(request_id):
    """Talep sil"""
    conn = get_db_connection()
    conn.execute('DELETE FROM requests WHERE id = ?', (request_id,))
    conn.commit()
    conn.close()
    
    flash('Talep silindi!', 'success')
    return redirect(url_for('requests.list_requests'))
