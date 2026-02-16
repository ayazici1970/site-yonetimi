# 🚀 PythonAnywhere Deployment Rehberi

Efesitesi Yönetimi Sistemi uygulamanızı PythonAnywhere'de yayınlamak için adım adım rehber.

## 📋 Ön Hazırlık

### 1. PythonAnywhere Hesabı Oluşturma

1. [PythonAnywhere](https://www.pythonanywhere.com/) adresine gidin
2. "Start running Python online in less than a minute!" butonuna tıklayın
3. **Beginner** (Ücretsiz) planı seçin
4. Hesap bilgilerinizi girin:
   - Username (bu sizin subdomain'iniz olacak: `username.pythonanywhere.com`)
   - Email
   - Password
5. Email onayını yapın

---

## 📦 Dosyaları Hazırlama

### Seçenek 1: GitHub ile (Önerilen)

#### A. GitHub Repository Oluşturma

1. [GitHub](https://github.com/) hesabınıza giriş yapın
2. "New repository" butonuna tıklayın
3. Repository bilgilerini girin:
   - Name: `site-yonetimi`
   - Description: "Efesitesi Yönetimi Sistemi"
   - **Private** seçin (önemli!)
4. "Create repository" tıklayın

#### B. Kodu GitHub'a Yükleme

Terminal'de proje klasörünüzde:

```bash
cd /Users/islem/site_yonetimi_new

# Git başlat (eğer yoksa)
git init

# Dosyaları ekle
git add .

# Commit yap
git commit -m "Initial commit - Efesitesi Yönetimi Sistemi"

# GitHub'a bağlan (YOUR-USERNAME yerine kendi kullanıcı adınızı yazın)
git remote add origin https://github.com/YOUR-USERNAME/site-yonetimi.git

# Ana branch'i main olarak ayarla
git branch -M main

# GitHub'a yükle
git push -u origin main
```

> **Not:** GitHub kullanıcı adı ve token isteyecektir. Token oluşturmak için:
> - GitHub → Settings → Developer settings → Personal access tokens → Generate new token
> - `repo` yetkisini seçin

---

### Seçenek 2: ZIP ile Upload

1. Proje klasörünüzü sıkıştırın (`.venv`, `__pycache__`, `*.db` hariç)
2. PythonAnywhere'de Files sekmesine gidin
3. ZIP dosyasını upload edin
4. Bash console'da unzip edin

---

## 🔧 PythonAnywhere Yapılandırması

### 1. Bash Console Açma

1. PythonAnywhere dashboard'da **Consoles** sekmesine gidin
2. **Bash** console başlatın

### 2. Kodu İndirme (GitHub kullanıyorsanız)

```bash
# Home dizinine gidin
cd ~

# Repository'yi clone edin
git clone https://github.com/YOUR-USERNAME/site-yonetimi.git

# Proje klasörüne girin
cd site-yonetimi
```

### 3. Virtual Environment Oluşturma

```bash
# Virtual environment oluştur (Python 3.10 önerilen)
mkvirtualenv --python=/usr/bin/python3.10 site_yonetimi_env

# Virtual environment'ı aktif et (otomatik aktif olmalı)
workon site_yonetimi_env

# Bağımlılıkları yükle
pip install -r requirements.txt
```

### 4. Veritabanını Hazırlama

```bash
# Veritabanını başlat
python database.py

# Veya mevcut veritabanınızı yükleyin
# (Yerel bilgisayarınızdan site_yonetimi.db dosyasını Files sekmesinden upload edin)
```

---

## 🌐 Web App Oluşturma

### 1. Web App Ayarları

1. PythonAnywhere dashboard'da **Web** sekmesine gidin
2. **Add a new web app** butonuna tıklayın
3. Domain seçin: `yourusername.pythonanywhere.com` (ücretsiz)
4. **Manual configuration** seçin
5. **Python 3.10** seçin
6. **Next** tıklayın

### 2. WSGI Dosyasını Yapılandırma

1. Web sekmesinde **WSGI configuration file** linkine tıklayın
2. Dosyanın içeriğini **tamamen silin**
3. Aşağıdaki kodu yapıştırın:

```python
import sys
import os

# Proje path'inizi ekleyin (YOUR-USERNAME yerine kendi kullanıcı adınızı yazın)
path = '/home/YOUR-USERNAME/site-yonetimi'
if path not in sys.path:
    sys.path.insert(0, path)

# Virtual environment'ı aktif et
# activate_this = '/home/YOUR-USERNAME/.virtualenvs/site_yonetimi_env/bin/activate_this.py'
# exec(open(activate_this).read(), {'__file__': activate_this})

# Flask uygulamasını import et
from app import app as application

# Production ortamı için environment variable
os.environ['FLASK_ENV'] = 'production'
```

4. **Save** butonuna tıklayın

### 3. Virtual Environment Ayarlama

1. Web sekmesine dönün
2. **Virtualenv** bölümünü bulun
3. Path girin: `/home/YOUR-USERNAME/.virtualenvs/site_yonetimi_env`
4. ✓ işareti görünmeli

### 4. Static Files Ayarlama

1. Web sekmesinde **Static files** bölümünü bulun
2. Yeni static file mapping ekleyin:

| URL | Directory |
|-----|-----------|
| `/static/` | `/home/YOUR-USERNAME/site-yonetimi/static/` |

### 5. Environment Variables (Opsiyonel ama Önerilen)

1. Bash console'da:

```bash
# .env dosyası oluştur
nano ~/.env

# Aşağıdaki satırı ekle (güçlü bir key oluşturun)
export SECRET_KEY='your-super-secret-key-here-change-this-123456'
export FLASK_ENV='production'

# Kaydet: Ctrl+X, Y, Enter
```

2. `.bashrc` dosyasına ekle:

```bash
nano ~/.bashrc

# En alta ekle:
source ~/.env

# Kaydet: Ctrl+X, Y, Enter
```

---

## 🚀 Yayınlama

### 1. Web App'i Başlatma

1. Web sekmesine gidin
2. Yeşil **Reload** butonuna tıklayın
3. Birkaç saniye bekleyin

### 2. Test Etme

1. `https://yourusername.pythonanywhere.com` adresine gidin
2. Login sayfası görünmeli
3. Giriş yapın:
   - Username: `admin`
   - Password: `admin123`

### 3. Hata Ayıklama

Eğer hata alırsanız:

1. Web sekmesinde **Error log** linkine tıklayın
2. Son hataları kontrol edin
3. Yaygın hatalar:
   - **ImportError**: Virtual environment yolu yanlış
   - **Database error**: Veritabanı dosyası yok veya izin sorunu
   - **Static files**: Static files path'i yanlış

---

## 🔄 Güncelleme Süreci

Kod değişikliği yaptığınızda:

### GitHub Kullanıyorsanız:

```bash
# Bash console'da
cd ~/site-yonetimi

# Son değişiklikleri çek
git pull origin main

# Virtual environment'ı aktif et
workon site_yonetimi_env

# Yeni bağımlılıklar varsa
pip install -r requirements.txt
```

### Manuel Upload Kullanıyorsanız:

1. Değişen dosyaları Files sekmesinden upload edin
2. Üzerine yazmasına izin verin

### Her İki Durumda da:

1. Web sekmesine gidin
2. **Reload** butonuna tıklayın

---

## 🔒 Güvenlik Önerileri

### 1. Admin Şifresini Değiştirme

İlk girişten sonra mutlaka admin şifresini değiştirin:

1. Kullanıcılar → admin → Şifre Değiştir

### 2. Secret Key Değiştirme

Production'da güçlü bir secret key kullanın:

```bash
# Python ile random key oluştur
python -c "import secrets; print(secrets.token_hex(32))"

# Çıktıyı .env dosyasına ekle
```

### 3. HTTPS Kullanımı

PythonAnywhere otomatik olarak HTTPS sağlar. `config.py`'de:
- `SESSION_COOKIE_SECURE = True` (production'da otomatik)

---

## 📊 İzleme ve Bakım

### Log Dosyaları

- **Error log**: Web sekmesinde, hataları gösterir
- **Server log**: Web sekmesinde, istekleri gösterir
- **Access log**: Web sekmesinde, ziyaretçileri gösterir

### CPU ve Disk Kullanımı

- Dashboard'da günlük CPU kullanımınızı görebilirsiniz
- Ücretsiz planda günlük 100 saniye CPU limiti var
- Disk kullanımı: 512MB limit

### Yedekleme

Düzenli olarak veritabanını yedekleyin:

```bash
# Bash console'da
cd ~/site-yonetimi
cp site_yonetimi.db site_yonetimi_backup_$(date +%Y%m%d).db
```

---

## 🆘 Sorun Giderme

### Uygulama Açılmıyor

1. Web sekmesinde **Reload** yapın
2. Error log'u kontrol edin
3. WSGI dosyasındaki path'leri kontrol edin
4. Virtual environment path'ini kontrol edin

### Static Files Yüklenmiyor

1. Static files mapping'i kontrol edin
2. Path'in doğru olduğundan emin olun
3. Reload yapın

### Database Hatası

1. Veritabanı dosyasının var olduğunu kontrol edin
2. Dosya izinlerini kontrol edin
3. Bash console'da `python database.py` çalıştırın

### Import Hatası

1. Virtual environment'ın aktif olduğunu kontrol edin
2. `pip install -r requirements.txt` tekrar çalıştırın
3. WSGI dosyasındaki import satırlarını kontrol edin

---

## 📞 Destek

- **PythonAnywhere Forum**: https://www.pythonanywhere.com/forums/
- **PythonAnywhere Help**: https://help.pythonanywhere.com/
- **PythonAnywhere Discord**: Resmi Discord kanalı

---

## ✅ Kontrol Listesi

Deployment öncesi:
- [ ] GitHub repository oluşturuldu (veya ZIP hazırlandı)
- [ ] `.gitignore` dosyası var
- [ ] `wsgi.py` dosyası var
- [ ] `requirements.txt` güncel

PythonAnywhere'de:
- [ ] Hesap oluşturuldu
- [ ] Kod yüklendi
- [ ] Virtual environment oluşturuldu
- [ ] Bağımlılıklar yüklendi
- [ ] Web app oluşturuldu
- [ ] WSGI dosyası yapılandırıldı
- [ ] Static files ayarlandı
- [ ] Veritabanı hazırlandı
- [ ] Web app reload edildi
- [ ] Test edildi

Güvenlik:
- [ ] Admin şifresi değiştirildi
- [ ] Secret key güncellendi
- [ ] HTTPS aktif

---

## 🎉 Tebrikler!

Uygulamanız artık canlıda! 

**URL:** `https://yourusername.pythonanywhere.com`

Başarılar! 🚀
