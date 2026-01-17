from datetime import datetime
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from database import get_db_connection
from services.dues_service import get_apartment_balance

def create_income_expense_report(start_date, end_date):
    """Gelir-gider raporu oluştur"""
    conn = get_db_connection()
    
    # Parse dates to extract year and month range
    start_dt = datetime.strptime(start_date, '%Y-%m-%d')
    end_dt = datetime.strptime(end_date, '%Y-%m-%d')
    
    # Gelirleri getir (income tablosundan)
    incomes = conn.execute('''
        SELECT category, SUM(amount) as total
        FROM income
        WHERE income_date BETWEEN ? AND ?
        GROUP BY category
    ''', (start_date, end_date)).fetchall()
    
    # Ödenen aidatları gelir olarak getir (income'da olmayan eski kayıtlar için)
    # Tarih aralığındaki tüm ayları dahil et
    dues_income = conn.execute('''
        SELECT SUM(paid_amount) as total
        FROM dues d
        WHERE (d.year > ? OR (d.year = ? AND d.month >= ?))
        AND (d.year < ? OR (d.year = ? AND d.month <= ?))
        AND d.status = 'paid'
        AND d.paid_amount > 0
        AND NOT EXISTS (
            SELECT 1 FROM income i 
            WHERE i.category = 'Aidat' 
            AND strftime('%Y', i.income_date) = CAST(d.year AS TEXT)
            AND strftime('%m', i.income_date) = printf('%02d', d.month)
            AND i.description LIKE '%' || (SELECT a.block || '-' || a.floor || '/' || a.number FROM apartments a WHERE a.id = d.apartment_id) || '%'
        )
    ''', (start_dt.year, start_dt.year, start_dt.month, 
          end_dt.year, end_dt.year, end_dt.month)).fetchone()['total'] or 0
    
    # Giderleri getir
    expenses = conn.execute('''
        SELECT category, SUM(amount) as total
        FROM expenses
        WHERE expense_date BETWEEN ? AND ?
        GROUP BY category
    ''', (start_date, end_date)).fetchall()
    
    # Toplam gelir (income tablosundan)
    total_income_from_table = conn.execute('''
        SELECT SUM(amount) as total
        FROM income
        WHERE income_date BETWEEN ? AND ?
    ''', (start_date, end_date)).fetchone()['total'] or 0
    
    # Toplam gider
    total_expense = conn.execute('''
        SELECT SUM(amount) as total
        FROM expenses
        WHERE expense_date BETWEEN ? AND ?
    ''', (start_date, end_date)).fetchone()['total'] or 0
    
    conn.close()
    
    # Gelirleri birleştir - income'da olmayan aidatları ekle
    incomes_list = list(incomes)
    if dues_income > 0:
        # Aidat kategorisi zaten varsa toplamı güncelle, yoksa ekle
        aidat_found = False
        for i, income in enumerate(incomes_list):
            if income['category'] == 'Aidat':
                incomes_list[i] = {'category': 'Aidat', 'total': income['total'] + dues_income}
                aidat_found = True
                break
        if not aidat_found:
            incomes_list.append({'category': 'Aidat', 'total': dues_income})
    
    # Toplam gelir = income tablosu + income'da olmayan aidatlar
    total_income = total_income_from_table + dues_income
    
    return {
        'incomes': incomes_list,
        'expenses': expenses,
        'total_income': total_income,
        'total_expense': total_expense,
        'balance': total_income - total_expense,
        'start_date': start_date,
        'end_date': end_date
    }

def create_dues_report(month=None, year=None):
    """Aidat raporu oluştur"""
    conn = get_db_connection()
    
    if month and year:
        dues_list = conn.execute('''
            SELECT d.*, a.block, a.floor, a.number, r.full_name
            FROM dues d
            LEFT JOIN apartments a ON d.apartment_id = a.id
            LEFT JOIN residents r ON a.id = r.apartment_id AND r.is_active = 1
            WHERE d.month = ? AND d.year = ?
            ORDER BY a.block, a.floor, a.number
        ''', (month, year)).fetchall()
    else:
        dues_list = conn.execute('''
            SELECT d.*, a.block, a.floor, a.number, r.full_name
            FROM dues d
            LEFT JOIN apartments a ON d.apartment_id = a.id
            LEFT JOIN residents r ON a.id = r.apartment_id AND r.is_active = 1
            ORDER BY d.year DESC, d.month DESC, a.block, a.floor, a.number
        ''').fetchall()
    
    conn.close()
    
    # İstatistikler
    total_amount = sum(d['amount'] for d in dues_list)
    total_paid = sum(d['paid_amount'] for d in dues_list)
    total_late_fee = sum(d['late_fee'] for d in dues_list)
    unpaid_count = sum(1 for d in dues_list if d['status'] != 'paid')
    
    return {
        'dues_list': dues_list,
        'total_amount': total_amount,
        'total_paid': total_paid,
        'total_late_fee': total_late_fee,
        'total_debt': total_amount + total_late_fee - total_paid,
        'unpaid_count': unpaid_count,
        'month': month,
        'year': year
    }

def generate_pdf_income_expense_report(report_data):
    """Gelir-gider PDF raporu oluştur"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm,
                           topMargin=2*cm, bottomMargin=2*cm)
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Başlık
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#1a237e'),
        spaceAfter=30,
        alignment=1  # Center
    )
    
    title = Paragraph(f"GELİR-GİDER RAPORU", title_style)
    elements.append(title)
    
    # Tarih aralığı
    date_text = f"{report_data['start_date']} - {report_data['end_date']}"
    date_para = Paragraph(date_text, styles['Normal'])
    elements.append(date_para)
    elements.append(Spacer(1, 20))
    
    # Gelirler tablosu
    elements.append(Paragraph("GELİRLER", styles['Heading2']))
    income_data = [['Kategori', 'Tutar (TL)']]
    for income in report_data['incomes']:
        income_data.append([income['category'], f"{income['total']:,.2f}"])
    income_data.append(['TOPLAM', f"{report_data['total_income']:,.2f}"])
    
    income_table = Table(income_data, colWidths=[12*cm, 4*cm])
    income_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e8eaf6')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    elements.append(income_table)
    elements.append(Spacer(1, 30))
    
    # Giderler tablosu
    elements.append(Paragraph("GİDERLER", styles['Heading2']))
    expense_data = [['Kategori', 'Tutar (TL)']]
    for expense in report_data['expenses']:
        expense_data.append([expense['category'], f"{expense['total']:,.2f}"])
    expense_data.append(['TOPLAM', f"{report_data['total_expense']:,.2f}"])
    
    expense_table = Table(expense_data, colWidths=[12*cm, 4*cm])
    expense_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#c62828')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#ffcdd2')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    elements.append(expense_table)
    elements.append(Spacer(1, 30))
    
    # Özet
    balance_color = colors.HexColor('#2e7d32') if report_data['balance'] >= 0 else colors.HexColor('#c62828')
    summary_data = [
        ['Toplam Gelir', f"{report_data['total_income']:,.2f} TL"],
        ['Toplam Gider', f"{report_data['total_expense']:,.2f} TL"],
        ['NET DURUM', f"{report_data['balance']:,.2f} TL"]
    ]
    
    summary_table = Table(summary_data, colWidths=[12*cm, 4*cm])
    summary_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, -1), (-1, -1), 14),
        ('TEXTCOLOR', (0, -1), (-1, -1), balance_color),
        ('LINEABOVE', (0, -1), (-1, -1), 2, colors.black),
        ('TOPPADDING', (0, -1), (-1, -1), 12)
    ]))
    elements.append(summary_table)
    
    # PDF oluştur
    doc.build(elements)
    buffer.seek(0)
    return buffer

def generate_pdf_dues_report(report_data):
    """Aidat PDF raporu oluştur"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=1.5*cm, leftMargin=1.5*cm,
                           topMargin=2*cm, bottomMargin=2*cm)
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Başlık
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#1a237e'),
        spaceAfter=30,
        alignment=1
    )
    
    if report_data['month'] and report_data['year']:
        month_names = ['', 'Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran',
                      'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
        title_text = f"AİDAT RAPORU - {month_names[report_data['month']]} {report_data['year']}"
    else:
        title_text = "AİDAT RAPORU - TÜM DÖNEMLER"
    
    title = Paragraph(title_text, title_style)
    elements.append(title)
    elements.append(Spacer(1, 20))
    
    # Aidat tablosu
    table_data = [['Daire', 'Sakin', 'Tutar', 'Ödenen', 'Gecikme', 'Kalan', 'Durum']]
    
    for dues in report_data['dues_list']:
        apartment_str = f"{dues['block'] or ''}-{dues['floor'] or ''}/{dues['number']}"
        remaining = dues['amount'] + dues['late_fee'] - dues['paid_amount']
        
        status_map = {
            'paid': 'Ödendi',
            'partial': 'Kısmi',
            'unpaid': 'Ödenmedi'
        }
        
        table_data.append([
            apartment_str,
            dues['full_name'] or '-',
            f"{dues['amount']:,.2f}",
            f"{dues['paid_amount']:,.2f}",
            f"{dues['late_fee']:,.2f}",
            f"{remaining:,.2f}",
            status_map.get(dues['status'], dues['status'])
        ])
    
    # Toplam satırı
    table_data.append([
        'TOPLAM', '', 
        f"{report_data['total_amount']:,.2f}",
        f"{report_data['total_paid']:,.2f}",
        f"{report_data['total_late_fee']:,.2f}",
        f"{report_data['total_debt']:,.2f}",
        f"{report_data['unpaid_count']} ödenmedi"
    ])
    
    dues_table = Table(table_data, colWidths=[2.5*cm, 4*cm, 2.2*cm, 2.2*cm, 2.2*cm, 2.2*cm, 2.5*cm])
    dues_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('FONTSIZE', (0, 1), (-1, -2), 8),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e8eaf6')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
    ]))
    elements.append(dues_table)
    
    # PDF oluştur
    doc.build(elements)
    buffer.seek(0)
    return buffer

def create_annual_dues_report(year):
    """Yıllık aidat raporu - her sakin için 12 ay tek satırda"""
    conn = get_db_connection()
    
    # Tüm sakinleri getir
    residents = conn.execute('''
        SELECT DISTINCT r.id, r.full_name, a.block, a.floor, a.number, a.id as apartment_id
        FROM residents r
        JOIN apartments a ON r.apartment_id = a.id
        WHERE r.is_active = 1
        ORDER BY a.block, a.floor, a.number
    ''').fetchall()
    
    report_data = []
    total_by_month = {month: 0 for month in range(1, 13)}
    
    for idx, resident in enumerate(residents, 1):
        row = {
            'no': idx,
            'full_name': resident['full_name'],
            'apartment': f"{resident['block'] or ''}-{resident['floor'] or ''}/{resident['number']}",
            'months': {}
        }
        
        # Her ay için ödeme durumunu getir
        for month in range(1, 13):
            dues = conn.execute('''
                SELECT paid_amount, amount, status
                FROM dues
                WHERE apartment_id = ? AND month = ? AND year = ?
            ''', (resident['apartment_id'], month, year)).fetchone()
            
            if dues:
                row['months'][month] = {
                    'paid': dues['paid_amount'],
                    'amount': dues['amount'],
                    'status': dues['status']
                }
                total_by_month[month] += dues['paid_amount']
            else:
                row['months'][month] = None
        
        report_data.append(row)
    
    conn.close()
    
    return {
        'year': year,
        'residents': report_data,
        'total_by_month': total_by_month
    }
