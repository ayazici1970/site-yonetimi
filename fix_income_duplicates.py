#!/usr/bin/env python3
"""
Gelir-Gider Veritabanı Temizleme ve Yeniden Hesaplama Script'i

Bu script:
1. Duplicate income kayıtlarını tespit eder ve temizler
2. Dues ve Income tablolarını senkronize eder
3. Dashboard istatistiklerini yeniden hesaplar
"""

import sqlite3
from datetime import datetime
import sys
import os

# Add parent directory to path to import config
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Config

DB_PATH = Config.DATABASE_PATH

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def find_duplicate_incomes():
    """Duplicate aidat gelir kayıtlarını bul"""
    conn = get_connection()
    
    # Aynı daire, ay, yıl için birden fazla aidat geliri var mı?
    duplicates = conn.execute('''
        SELECT 
            category,
            description,
            strftime('%Y-%m', income_date) as period,
            COUNT(*) as count,
            SUM(amount) as total_amount,
            GROUP_CONCAT(id) as ids
        FROM income
        WHERE category = 'Aidat'
        GROUP BY description, strftime('%Y-%m', income_date)
        HAVING COUNT(*) > 1
        ORDER BY period DESC
    ''').fetchall()
    
    conn.close()
    return duplicates

def clean_duplicate_incomes():
    """Duplicate income kayıtlarını temizle - en yüksek tutarlı olanı tut"""
    conn = get_connection()
    cursor = conn.cursor()
    
    duplicates = find_duplicate_incomes()
    cleaned_count = 0
    
    for dup in duplicates:
        ids = [int(x) for x in dup['ids'].split(',')]
        
        # Her bir ID için tutarı al
        records = []
        for record_id in ids:
            record = cursor.execute('SELECT * FROM income WHERE id = ?', (record_id,)).fetchone()
            records.append(record)
        
        # En yüksek tutarlı olanı bul
        max_record = max(records, key=lambda x: x['amount'])
        
        # Diğerlerini sil
        for record in records:
            if record['id'] != max_record['id']:
                cursor.execute('DELETE FROM income WHERE id = ?', (record['id'],))
                cleaned_count += 1
                print(f"✓ Silindi: ID {record['id']} - {record['amount']}₺ (Tutuldu: ID {max_record['id']} - {max_record['amount']}₺)")
    
    conn.commit()
    conn.close()
    
    return cleaned_count

def sync_dues_with_income():
    """Dues tablosundaki ödemelerle income tablosunu senkronize et"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Ödeme yapılmış tüm aidatları al
    paid_dues = cursor.execute('''
        SELECT d.*, a.block, a.floor, a.number, r.full_name
        FROM dues d
        LEFT JOIN apartments a ON d.apartment_id = a.id
        LEFT JOIN residents r ON a.id = r.apartment_id AND r.is_active = 1
        WHERE d.paid_amount > 0
    ''').fetchall()
    
    synced_count = 0
    
    month_names = {
        1: 'Ocak', 2: 'Şubat', 3: 'Mart', 4: 'Nisan',
        5: 'Mayıs', 6: 'Haziran', 7: 'Temmuz', 8: 'Ağustos',
        9: 'Eylül', 10: 'Ekim', 11: 'Kasım', 12: 'Aralık'
    }
    
    for dues in paid_dues:
        apartment_desc = f"{dues['block'] or ''}-{dues['floor'] or ''}/{dues['number']}"
        resident_name = dues['full_name'] if dues['full_name'] else 'Bilinmiyor'
        description = f"Aidat Ödemesi - {month_names[dues['month']]} {dues['year']} - Daire: {apartment_desc} - {resident_name}"
        
        # Bu aidat için income kaydı var mı?
        existing = cursor.execute('''
            SELECT id, amount FROM income
            WHERE category = 'Aidat'
            AND description LIKE ?
            AND strftime('%m', income_date) = ?
            AND strftime('%Y', income_date) = ?
        ''', (f'%{apartment_desc}%', f'{dues["month"]:02d}', str(dues['year']))).fetchone()
        
        if existing:
            # Tutar farklıysa güncelle
            if existing['amount'] != dues['paid_amount']:
                cursor.execute('''
                    UPDATE income 
                    SET amount = ?, description = ?
                    WHERE id = ?
                ''', (dues['paid_amount'], description, existing['id']))
                synced_count += 1
                print(f"✓ Güncellendi: {apartment_desc} - {month_names[dues['month']]} {dues['year']} - {existing['amount']}₺ → {dues['paid_amount']}₺")
        else:
            # Income kaydı yoksa oluştur
            payment_date = dues['payment_date'] if dues['payment_date'] else f"{dues['year']}-{dues['month']:02d}-01"
            cursor.execute('''
                INSERT INTO income (category, description, amount, income_date)
                VALUES (?, ?, ?, ?)
            ''', ('Aidat', description, dues['paid_amount'], payment_date))
            synced_count += 1
            print(f"✓ Eklendi: {apartment_desc} - {month_names[dues['month']]} {dues['year']} - {dues['paid_amount']}₺")
    
    conn.commit()
    conn.close()
    
    return synced_count

def calculate_totals():
    """Toplam gelir, gider ve net durumu hesapla"""
    conn = get_connection()
    
    total_income = conn.execute('SELECT SUM(amount) as total FROM income').fetchone()['total'] or 0
    total_expense = conn.execute('SELECT SUM(amount) as total FROM expenses').fetchone()['total'] or 0
    net_balance = total_income - total_expense
    
    # Bu ay
    current_month = datetime.now().month
    current_year = datetime.now().year
    
    monthly_income = conn.execute('''
        SELECT SUM(amount) as total FROM income
        WHERE strftime('%m', income_date) = ? AND strftime('%Y', income_date) = ?
    ''', (f'{current_month:02d}', str(current_year))).fetchone()['total'] or 0
    
    monthly_expense = conn.execute('''
        SELECT SUM(amount) as total FROM expenses
        WHERE strftime('%m', expense_date) = ? AND strftime('%Y', expense_date) = ?
    ''', (f'{current_month:02d}', str(current_year))).fetchone()['total'] or 0
    
    conn.close()
    
    return {
        'total_income': total_income,
        'total_expense': total_expense,
        'net_balance': net_balance,
        'monthly_income': monthly_income,
        'monthly_expense': monthly_expense,
        'monthly_balance': monthly_income - monthly_expense
    }

def main():
    print("=" * 60)
    print("GELİR-GİDER VERİTABANI TEMİZLEME VE YENİDEN HESAPLAMA")
    print("=" * 60)
    print()
    
    # 1. Duplicate kayıtları bul
    print("1️⃣  Duplicate income kayıtları kontrol ediliyor...")
    duplicates = find_duplicate_incomes()
    
    if duplicates:
        print(f"   ⚠️  {len(duplicates)} duplicate kayıt grubu bulundu!")
        print()
        for dup in duplicates:
            print(f"   📋 {dup['description'][:50]}...")
            print(f"      Dönem: {dup['period']} | Kayıt sayısı: {dup['count']} | Toplam: {dup['total_amount']}₺")
        print()
        
        # Temizle
        print("2️⃣  Duplicate kayıtlar temizleniyor...")
        cleaned = clean_duplicate_incomes()
        print(f"   ✅ {cleaned} duplicate kayıt silindi!")
        print()
    else:
        print("   ✅ Duplicate kayıt bulunamadı!")
        print()
    
    # 2. Dues ve Income senkronizasyonu
    print("3️⃣  Dues ve Income tabloları senkronize ediliyor...")
    synced = sync_dues_with_income()
    print(f"   ✅ {synced} kayıt senkronize edildi!")
    print()
    
    # 3. Toplam hesaplama
    print("4️⃣  Toplam tutarlar hesaplanıyor...")
    totals = calculate_totals()
    print()
    print("=" * 60)
    print("SONUÇLAR")
    print("=" * 60)
    print()
    print("📊 TOPLAM (TÜM ZAMANLAR)")
    print(f"   💰 Toplam Gelir:  {totals['total_income']:,.2f} ₺")
    print(f"   💸 Toplam Gider:  {totals['total_expense']:,.2f} ₺")
    print(f"   {'✅' if totals['net_balance'] >= 0 else '⚠️ '} Net Durum:    {totals['net_balance']:,.2f} ₺")
    print()
    print("📅 BU AY")
    print(f"   💰 Gelir:  {totals['monthly_income']:,.2f} ₺")
    print(f"   💸 Gider:  {totals['monthly_expense']:,.2f} ₺")
    print(f"   {'✅' if totals['monthly_balance'] >= 0 else '⚠️ '} Bakiye: {totals['monthly_balance']:,.2f} ₺")
    print()
    print("=" * 60)
    print("✅ İşlem tamamlandı! Dashboard'u yenileyebilirsiniz.")
    print("=" * 60)

if __name__ == '__main__':
    main()
