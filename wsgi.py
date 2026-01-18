"""
WSGI entry point for PythonAnywhere deployment
"""
import sys
import os

# PythonAnywhere'de projenizin path'ini ekleyin
# Örnek: /home/yourusername/site_yonetimi_new
# path = '/home/yourusername/site_yonetimi_new'
# if path not in sys.path:
#     sys.path.insert(0, path)

# Flask uygulamasını import et
from app import app as application

# PythonAnywhere WSGI server'ı 'application' değişkenini arar
# app.py'deki 'app' değişkenini 'application' olarak export ediyoruz

if __name__ == '__main__':
    application.run()
