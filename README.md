# Öğrenci–Danışman Görüşme ve Proje Takip Sistemi

Öğrenci grupları ile danışman öğretim üyeleri arasındaki görüşme, görev, teslim ve geri bildirim süreçlerini tek ortamda yöneten web uygulaması.

## Teknolojiler
- Python, Django
- Microsoft SQL Server (SQLEXPRESS)
- mssql-django, ODBC Driver 18 for SQL Server

## Gereksinimler
- Python 3.10 veya üstü
- SQL Server Express ve SQL Server Management Studio (SSMS)
- ODBC Driver 18 for SQL Server

## Kurulum
1. SSMS'te `OgrenciDanismanTakip` adında bir veritabanı oluşturun.
2. Sanal ortam oluşturun: `python -m venv venv`
3. Etkinleştirin: `.\venv\Scripts\Activate.ps1`
4. Paketleri kurun: `pip install -r requirements.txt`
5. Tabloları oluşturun: `python manage.py migrate`
6. (İsteğe bağlı) Örnek veri ekleyin: `python manage.py shell -c "exec(open('ornek_veri.py', encoding='utf-8').read())"`
7. Çalıştırın: `python manage.py runserver`

## Veritabanı bağlantısı
Bağlantı ayarı `takip_sistemi/settings.py` dosyasındaki `DATABASES` bölümündedir. Sunucu `.\SQLEXPRESS`, kimlik doğrulama Windows Authentication ile yapılır.

## Modeller
`takip/models.py` dosyasında ERD ile birebir 9 model bulunur:
Kullanici, ProjeGrubu, GrupUyesi, MusaitlikSlotu, GorusmeTalebi, Gorev, Teslim, GeriBildirim, Bildirim

## Proje yönetimi
İş takibi Jira üzerinden yapılmaktadır. Commit mesajları ilgili Jira kaydının numarasıyla (SVT-xx) başlar.