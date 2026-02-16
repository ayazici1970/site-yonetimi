# Efesitesi Yönetimi Sistemi v1.1

Orta ölçekli siteler için kapsamlı, modern ve kullanıcı dostu site yönetimi uygulaması.

## 🚀 Versiyon 1.1 - Özellikler

### Modüller
- ✅ **Kullanıcı Yönetimi**: Güvenli login, rol bazlı yetkilendirme
- ✅ **Daire Yönetimi**: Blok, kat, daire bilgileri, aidat katsayısı
- ✅ **Site Sakinleri**: Detaylı sakin kayıtları, iletişim bilgileri
- ✅ **Aidat Yönetimi**: Otomatik oluşturma, ödeme takibi, gecikme cezası
- ✅ **Gelir-Gider**: Kategorize edilmiş finansal kayıtlar
- ✅ **Duyurular**: Site sakinleri için duyuru sistemi
- ✅ **Talep/Şikayet**: Öncelikli talep takip sistemi
- ✅ **Raporlama**: PDF formatında detaylı raporlar

### Tasarım
- 🎨 Modern dark mode arayüz
- 🌈 Gradient ve glassmorphism efektler
- 📱 Responsive tasarım (mobil, tablet, desktop)
- ⚡ Smooth animasyonlar
- 🎯 Kullanıcı dostu navigasyon

## 📋 Gereksinimler

- Python 3.9+
- pip3

## 🔧 Kurulum

```bash
# Bağımlılıkları yükle
pip3 install -r requirements.txt

# Veritabanını başlat (ilk çalıştırmada otomatik)
python3 database.py

# Uygulamayı başlat
python3 app.py
```

## 🌐 Kullanım

Uygulama başlatıldıktan sonra tarayıcınızda açın:
```
http://localhost:5001
```

**Varsayılan Giriş Bilgileri:**
- Kullanıcı Adı: `admin`
- Şifre: `admin123`

> ⚠️ **Önemli**: İlk girişten sonra admin şifresini değiştirmeniz önerilir.

## 📁 Proje Yapısı

```
site_yonetimi_new/
├── app.py                  # Ana uygulama
├── config.py              # Konfigürasyon
├── database.py            # Veritabanı şeması
├── auth.py                # Kimlik doğrulama
├── requirements.txt       # Bağımlılıklar
├── routes/                # API endpoint'leri
├── services/              # İş mantığı
├── static/                # CSS, JS, görseller
└── templates/             # HTML şablonları
```

## 💡 Hızlı Başlangıç

1. **Daire Ekle**: Daireler → Yeni Daire Ekle
2. **Sakin Kaydet**: Site Sakinleri → Yeni Sakin Ekle → Daire seç
3. **Aidat Oluştur**: Aidat Yönetimi → Aidat Oluştur → Ay/Yıl/Tutar gir
4. **Ödeme Kaydet**: Aidat listesinden → Ödeme Kaydet
5. **Rapor Al**: Raporlar → İlgili rapor → PDF İndir

## 🔒 Güvenlik

- Şifreler bcrypt ile hashlenmiş
- Session bazlı kimlik doğrulama
- Rol bazlı erişim kontrolü (admin/user)
- SQL injection koruması
- CSRF koruması

## 📊 Veritabanı

SQLite veritabanı kullanılmaktadır:
- `site_yonetimi.db` - Ana veritabanı dosyası
- 8 tablo: users, apartments, residents, dues, income, expenses, announcements, requests

## 🎯 Öne Çıkan Özellikler

### Aidat Yönetimi
- Tüm daireler için toplu aidat oluşturma
- Daire katsayısına göre otomatik hesaplama
- Gecikme cezası otomatik hesaplama
- Borçlu listesi ve detaylı takip

### Raporlama
- Gelir-Gider raporu (tarih aralığı)
- Aidat raporu (aylık/tüm dönemler)
- PDF formatında profesyonel raporlar

### Dashboard
- Anlık istatistikler
- Son duyurular ve talepler
- Hızlı işlem butonları
- Finansal özet

## 🛠️ Teknoloji Stack

- **Backend**: Python 3.9, Flask 3.0
- **Veritabanı**: SQLite
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **PDF**: ReportLab
- **Güvenlik**: Werkzeug (bcrypt)

## 📝 Notlar

- Development modda çalışmaktadır
- Production için WSGI server (Gunicorn) kullanılmalı
- `SECRET_KEY` production'da değiştirilmeli
- Düzenli veritabanı yedeği alınması önerilir

## 🐛 Sorun Giderme

**Port zaten kullanımda hatası:**
- `app.py` dosyasında port numarasını değiştirin (varsayılan: 5001)

**Flask modülü bulunamadı:**
```bash
pip3 install -r requirements.txt
```

**Veritabanı hatası:**
```bash
python3 database.py
```

## 📄 Lisans

Bu proje özel kullanım için geliştirilmiştir.

## 📞 Destek

Sorularınız için proje sahibi ile iletişime geçin.

---

**Versiyon**: 1.1  
**Tarih**: 15 Ocak 2026  
**Geliştirici**: Alper Yazıcı
