from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, session
from auth import login_required, admin_or_user_required
from services.report_service import (
    create_income_expense_report, 
    create_dues_report,
    generate_pdf_income_expense_report,
    generate_pdf_dues_report
)
from datetime import datetime

report_bp = Blueprint('reports', __name__, url_prefix='/reports')

@report_bp.route('/')
@login_required
def reports_home():
    """Raporlama ana sayfası"""
    return render_template('reports/home.html')

@report_bp.route('/income-expense', methods=['GET', 'POST'])
@login_required
@admin_or_user_required
def income_expense_report():
    """Gelir-gider raporu"""
    if request.method == 'POST':
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        
        report_data = create_income_expense_report(start_date, end_date)
        
        # PDF oluştur
        if request.form.get('action') == 'pdf':
            pdf_buffer = generate_pdf_income_expense_report(report_data)
            return send_file(
                pdf_buffer,
                as_attachment=True,
                download_name=f'gelir_gider_raporu_{start_date}_{end_date}.pdf',
                mimetype='application/pdf'
            )
        
        return render_template('reports/income_expense.html', report=report_data)
    
    return render_template('reports/income_expense_form.html')

@report_bp.route('/dues', methods=['GET', 'POST'])
@login_required
def dues_report():
    """Aidat raporu - yıl bazlı"""
    from database import get_db_connection
    
    # Mevcut yılları getir
    conn = get_db_connection()
    available_years = conn.execute('''
        SELECT DISTINCT year FROM dues ORDER BY year DESC
    ''').fetchall()
    conn.close()
    
    if request.method == 'POST' or request.args.get('year'):
        year = request.form.get('year', type=int) or request.args.get('year', type=int)
        
        if year:
            from services.report_service import create_annual_dues_report
            report_data = create_annual_dues_report(year)
            return render_template('reports/dues_annual.html', report=report_data)
    
    return render_template('reports/dues_form.html', available_years=available_years)
