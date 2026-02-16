from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from auth import verify_password, create_user, admin_required, login_required
from database import get_db_connection

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login sayfası"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = verify_password(username, password)
        
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']
            session['role'] = user['role']
            flash(f'Hoş geldiniz, {user["full_name"]}!', 'success')
            
            # Member kullanıcılar harita sayfasına, diğerleri dashboard'a yönlendirilir
            if user['role'] == 'member':
                return redirect(url_for('map.index'))
            else:
                return redirect(url_for('dashboard'))
        else:
            flash('Kullanıcı adı veya şifre hatalı!', 'danger')
    
    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    """Çıkış yap"""
    session.clear()
    flash('Başarıyla çıkış yaptınız.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/users')
@admin_required
def list_users():
    """Kullanıcı listesi"""
    conn = get_db_connection()
    users = conn.execute('SELECT * FROM users ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template('users/list.html', users=users)

@auth_bp.route('/users/add', methods=['GET', 'POST'])
@admin_required
def add_user():
    """Yeni kullanıcı ekle"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        full_name = request.form.get('full_name')
        role = request.form.get('role', 'user')
        
        user_id = create_user(username, password, full_name, role)
        
        if user_id:
            flash('Kullanıcı başarıyla oluşturuldu!', 'success')
            return redirect(url_for('auth.list_users'))
        else:
            flash('Kullanıcı oluşturulamadı. Bu kullanıcı adı zaten kullanılıyor olabilir.', 'danger')
    
    return render_template('users/add.html')

@auth_bp.route('/users/delete/<int:user_id>', methods=['POST'])
@admin_required
def delete_user(user_id):
    """Kullanıcı sil"""
    if user_id == session['user_id']:
        flash('Kendi hesabınızı silemezsiniz!', 'danger')
        return redirect(url_for('auth.list_users'))
    
    conn = get_db_connection()
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    
    flash('Kullanıcı başarıyla silindi!', 'success')
    return redirect(url_for('auth.list_users'))
