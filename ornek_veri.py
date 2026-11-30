from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.utils import timezone

from takip.models import (Kullanici, ProjeGrubu, GrupUyesi, MusaitlikSlotu,
                          GorusmeTalebi, Gorev, Teslim, GeriBildirim, Bildirim)

simdi = timezone.now()

dan, _ = Kullanici.objects.get_or_create(
    eposta='mehmet@ornek.com',
    defaults=dict(ad_soyad='Dr. Mehmet Yılmaz', sifre_hash='ornek_hash', rol='danisman'))
ali, _ = Kullanici.objects.get_or_create(
    eposta='ali@ornek.com',
    defaults=dict(ad_soyad='Ali Demir', sifre_hash='ornek_hash', rol='ogrenci'))
ayse, _ = Kullanici.objects.get_or_create(
    eposta='ayse@ornek.com',
    defaults=dict(ad_soyad='Ayşe Kaya', sifre_hash='ornek_hash', rol='ogrenci'))

grup, _ = ProjeGrubu.objects.get_or_create(
    proje_adi='Öğrenci Danışman Takip Sistemi',
    defaults=dict(aciklama='Bitirme projesi', danisman=dan))
GrupUyesi.objects.get_or_create(grup=grup, ogrenci=ali)
GrupUyesi.objects.get_or_create(grup=grup, ogrenci=ayse)

if not MusaitlikSlotu.objects.exists():
    slot = MusaitlikSlotu.objects.create(
        danisman=dan, baslangic=simdi + timedelta(days=2),
        bitis=simdi + timedelta(days=2, hours=1), durum='dolu')
    GorusmeTalebi.objects.create(
        slot=slot, grup=grup, konu='Proje ilerleme görüşmesi', durum='onaylandi')
    gorev = Gorev.objects.create(
        grup=grup, baslik='Gereksinim raporu',
        aciklama='İşlevsel gereksinimleri listeleyin.',
        son_teslim_tarihi=simdi + timedelta(days=7), durum='teslim_edildi')
    t1 = Teslim.objects.create(gorev=gorev, versiyon_no=1, durum='duzeltme_istendi')
    GeriBildirim.objects.create(
        teslim=t1, yorum='Kabul kriterlerini ekleyin.', karar='duzeltme')
    Teslim.objects.create(gorev=gorev, versiyon_no=2, durum='teslim_edildi')
    Bildirim.objects.create(alici=ali, mesaj='Görevinizde düzeltme istendi.')

# Dosyası olmayan teslimlere örnek dosya ekle
for t in Teslim.objects.filter(dosya=''):
    ad = f'rapor_v{t.versiyon_no}.txt'
    icerik = f'Gereksinim raporu - surum {t.versiyon_no}\n'.encode('utf-8')
    t.dosya.save(ad, ContentFile(icerik), save=False)
    t.dosya_adi = ad
    t.save()
    print(f'Dosya yüklendi: {t.dosya.name} ({t.dosya_boyutu} bayt)')

# İzin verilmeyen dosya türü reddedilmeli
gorev = Gorev.objects.first()
hatali = Teslim(gorev=gorev, versiyon_no=99, dosya=ContentFile(b'x', name='virus.exe'))
try:
    hatali.full_clean()
    print('UYARI: .exe dosyası kabul edildi!')
except ValidationError as e:
    print('Beklenen hata (.exe reddedildi):', e.message_dict.get('dosya'))

print('Örnek veri eklendi')