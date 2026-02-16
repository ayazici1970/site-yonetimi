#!/usr/bin/env python3
"""
Test Member Kullanıcısı Oluşturma Script'i
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from auth import create_user

def main():
    print("=" * 60)
    print("TEST MEMBER KULLANICISI OLUŞTURMA")
    print("=" * 60)
    print()
    
    # Member kullanıcısı oluştur
    print("Member kullanıcısı oluşturuluyor...")
    user_id = create_user(
        username='member',
        password='member123',
        full_name='Test Üye',
        role='member'
    )
    
    if user_id:
        print(f"✅ Member kullanıcısı oluşturuldu! (ID: {user_id})")
        print()
        print("Giriş Bilgileri:")
        print("  Kullanıcı adı: member")
        print("  Şifre: member123")
        print("  Rol: member")
        print()
        print("Bu kullanıcı sadece şunlara erişebilir:")
        print("  ✅ Duyurular (görüntüleme)")
        print("  ✅ Talepler (görüntüleme + ekleme)")
        print("  ✅ Raporlar (sadece yıllık aidat raporu)")
    else:
        print("❌ Kullanıcı oluşturulamadı! (Muhtemelen zaten mevcut)")
    
    print()
    print("=" * 60)

if __name__ == '__main__':
    main()
