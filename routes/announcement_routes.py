from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from auth import login_required, admin_or_user_required
from database import get_db_connection

announcement_bp = Blueprint('announcements', __name__, url_prefix='/announcements')

@announcement_bp.route('/')
@login_required
def list_announcements():
    """Duyuru listesi"""
    conn = get_db_connection()
    announcements = conn.execute('''
        SELECT a.*, u.full_name as created_by_name
        FROM announcements a
        LEFT JOIN users u ON a.created_by = u.id
        ORDER BY a.created_at DESC
    ''').fetchall()
    conn.close()
    return render_template('announcements/list.html', announcements=announcements)

@announcement_bp.route('/add', methods=['GET', 'POST'])
@login_required
@admin_or_user_required
def add_announcement():
    """Yeni duyuru ekle"""
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        is_active = request.form.get('is_active') == 'on'
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO announcements (title, content, is_active, created_by)
            VALUES (?, ?, ?, ?)
        ''', (title, content, is_active, session['user_id']))
        conn.commit()
        conn.close()
        
        flash('Duyuru oluşturuldu!', 'success')
        return redirect(url_for('announcements.list_announcements'))
    
    return render_template('announcements/add.html')

@announcement_bp.route('/edit/<int:announcement_id>', methods=['GET', 'POST'])
@login_required
@admin_or_user_required
def edit_announcement(announcement_id):
    """Duyuru düzenle"""
    conn = get_db_connection()
    
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        is_active = request.form.get('is_active') == 'on'
        
        conn.execute('''
            UPDATE announcements 
            SET title = ?, content = ?, is_active = ?
            WHERE id = ?
        ''', (title, content, is_active, announcement_id))
        conn.commit()
        conn.close()
        
        flash('Duyuru güncellendi!', 'success')
        return redirect(url_for('announcements.list_announcements'))
    
    announcement = conn.execute('SELECT * FROM announcements WHERE id = ?', (announcement_id,)).fetchone()
    conn.close()
    
    return render_template('announcements/edit.html', announcement=announcement)

@announcement_bp.route('/delete/<int:announcement_id>', methods=['POST'])
@login_required
@admin_or_user_required
def delete_announcement(announcement_id):
    """Duyuru sil"""
    conn = get_db_connection()
    conn.execute('DELETE FROM announcements WHERE id = ?', (announcement_id,))
    conn.commit()
    conn.close()
    
    flash('Duyuru silindi!', 'success')
    return redirect(url_for('announcements.list_announcements'))
