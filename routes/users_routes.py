from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from auth import admin_required, create_user
from database import get_db_connection

users_bp = Blueprint('users', __name__, url_prefix='/users')

@users_bp.route('/')
@admin_required
def list_users():
    """Kullanıcı listesi"""
    conn = get_db_connection()
    users = conn.execute('''
        SELECT id, username, full_name, role, is_active, created_at
        FROM users
        ORDER BY created_at DESC
    ''').fetchall()
    conn.close()
    
    return render_template('users/list.html', users=users)

@users_bp.route('/add', methods=['GET', 'POST'])
@admin_required
def add_user():
    """Yeni kullanıcı ekle"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        full_name = request.form.get('full_name')
        role = request.form.get('role', 'user')
        
        # Validasyon
        if not username or not password or not full_name:
            flash('Tüm alanları doldurun!', 'danger')
            return redirect(url_for('users.add_user'))
        
        # Kullanıcı adı kontrolü
        conn = get_db_connection()
        existing = conn.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if existing:
            flash('Bu kullanıcı adı zaten kullanılıyor!', 'danger')
            return redirect(url_for('users.add_user'))
        
        # Kullanıcı oluştur
        user_id = create_user(username, password, full_name, role)
        
        if user_id:
            flash(f'Kullanıcı "{username}" başarıyla oluşturuldu!', 'success')
            return redirect(url_for('users.list_users'))
        else:
            flash('Kullanıcı oluşturulurken bir hata oluştu!', 'danger')
    
    return render_template('users/add.html')

@users_bp.route('/toggle/<int:user_id>', methods=['POST'])
@admin_required
def toggle_user(user_id):
    """Kullanıcıyı aktif/pasif yap"""
    conn = get_db_connection()
    
    # Kendi hesabını devre dışı bırakmasını engelle
    if user_id == session.get('user_id'):
        flash('Kendi hesabınızı devre dışı bırakamazsınız!', 'danger')
        conn.close()
        return redirect(url_for('users.list_users'))
    
    user = conn.execute('SELECT is_active FROM users WHERE id = ?', (user_id,)).fetchone()
    
    if user:
        new_status = 0 if user['is_active'] else 1
        conn.execute('UPDATE users SET is_active = ? WHERE id = ?', (new_status, user_id))
        conn.commit()
        flash('Kullanıcı durumu güncellendi!', 'success')
    
    conn.close()
    return redirect(url_for('users.list_users'))
