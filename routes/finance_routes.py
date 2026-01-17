from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from auth import login_required
from database import get_db_connection
from datetime import datetime

finance_bp = Blueprint('finance', __name__, url_prefix='/finance')

# Gelir kategorileri
INCOME_CATEGORIES = ['Aidat', 'Ortak Alan Kirası', 'Otopark Kirası', 'Diğer']

# Gider kategorileri
EXPENSE_CATEGORIES = {
    'Demirbaş': ['Mobilya', 'Elektronik', 'Beyaz Eşya', 'Diğer'],
    'Maaş': ['Site Görevlisi', 'Güvenlik', 'Temizlik', 'Diğer'],
    'Fatura': ['Elektrik', 'Su', 'Doğalgaz', 'İnternet', 'Telefon', 'Diğer'],
    'Bakım-Onarım': ['Asansör', 'Hidrofor', 'Jeneratör', 'Bina', 'Bahçe', 'Diğer'],
    'Diğer': ['Çeşitli']
}

@finance_bp.route('/')
@login_required
def finance_dashboard():
    """Finans özet sayfası"""
    conn = get_db_connection()
    
    # Bu ay için özet
    current_month = datetime.now().month
    current_year = datetime.now().year
    
    # Toplam gelir
    total_income = conn.execute('''
        SELECT SUM(amount) as total FROM income
        WHERE strftime('%m', income_date) = ? AND strftime('%Y', income_date) = ?
    ''', (f'{current_month:02d}', str(current_year))).fetchone()['total'] or 0
    
    # Toplam gider
    total_expense = conn.execute('''
        SELECT SUM(amount) as total FROM expenses
        WHERE strftime('%m', expense_date) = ? AND strftime('%Y', expense_date) = ?
    ''', (f'{current_month:02d}', str(current_year))).fetchone()['total'] or 0
    
    # Son işlemler
    recent_incomes = conn.execute('''
        SELECT * FROM income ORDER BY income_date DESC, created_at DESC LIMIT 5
    ''').fetchall()
    
    recent_expenses = conn.execute('''
        SELECT * FROM expenses ORDER BY expense_date DESC, created_at DESC LIMIT 5
    ''').fetchall()
    
    conn.close()
    
    return render_template('finance/dashboard.html',
                         total_income=total_income,
                         total_expense=total_expense,
                         balance=total_income - total_expense,
                         recent_incomes=recent_incomes,
                         recent_expenses=recent_expenses)

# Gelir İşlemleri
@finance_bp.route('/income')
@login_required
def list_income():
    """Gelir listesi"""
    conn = get_db_connection()
    incomes = conn.execute('''
        SELECT i.*, u.full_name as created_by_name
        FROM income i
        LEFT JOIN users u ON i.created_by = u.id
        ORDER BY i.income_date DESC, i.created_at DESC
    ''').fetchall()
    conn.close()
    return render_template('finance/income_list.html', incomes=incomes)

@finance_bp.route('/income/add', methods=['GET', 'POST'])
@login_required
def add_income():
    """Yeni gelir ekle"""
    if request.method == 'POST':
        category = request.form.get('category')
        amount = float(request.form.get('amount'))
        description = request.form.get('description')
        income_date = request.form.get('income_date')
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO income (category, amount, description, income_date, created_by)
            VALUES (?, ?, ?, ?, ?)
        ''', (category, amount, description, income_date, session['user_id']))
        conn.commit()
        conn.close()
        
        flash('Gelir kaydı eklendi!', 'success')
        return redirect(url_for('finance.list_income'))
    
    return render_template('finance/income_add.html', categories=INCOME_CATEGORIES)

@finance_bp.route('/income/delete/<int:income_id>', methods=['POST'])
@login_required
def delete_income(income_id):
    """Gelir kaydını sil"""
    conn = get_db_connection()
    conn.execute('DELETE FROM income WHERE id = ?', (income_id,))
    conn.commit()
    conn.close()
    
    flash('Gelir kaydı silindi!', 'success')
    return redirect(url_for('finance.list_income'))

# Gider İşlemleri
@finance_bp.route('/expenses')
@login_required
def list_expenses():
    """Gider listesi"""
    conn = get_db_connection()
    expenses = conn.execute('''
        SELECT e.*, u.full_name as created_by_name
        FROM expenses e
        LEFT JOIN users u ON e.created_by = u.id
        ORDER BY e.expense_date DESC, e.created_at DESC
    ''').fetchall()
    conn.close()
    return render_template('finance/expense_list.html', expenses=expenses)

@finance_bp.route('/expenses/add', methods=['GET', 'POST'])
@login_required
def add_expense():
    """Yeni gider ekle"""
    if request.method == 'POST':
        category = request.form.get('category')
        subcategory = request.form.get('subcategory')
        amount = float(request.form.get('amount'))
        description = request.form.get('description')
        expense_date = request.form.get('expense_date')
        invoice_no = request.form.get('invoice_no')
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO expenses (category, subcategory, amount, description, expense_date, invoice_no, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (category, subcategory, amount, description, expense_date, invoice_no, session['user_id']))
        conn.commit()
        conn.close()
        
        flash('Gider kaydı eklendi!', 'success')
        return redirect(url_for('finance.list_expenses'))
    
    return render_template('finance/expense_add.html', categories=EXPENSE_CATEGORIES)

@finance_bp.route('/expenses/delete/<int:expense_id>', methods=['POST'])
@login_required
def delete_expense(expense_id):
    """Gider kaydını sil"""
    conn = get_db_connection()
    conn.execute('DELETE FROM expenses WHERE id = ?', (expense_id,))
    conn.commit()
    conn.close()
    
    flash('Gider kaydı silindi!', 'success')
    return redirect(url_for('finance.list_expenses'))
