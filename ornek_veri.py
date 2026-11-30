from datetime import timedelta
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
    t1 = Teslim.objects.create(
        gorev=gorev, versiyon_no=1, dosya_adi='rapor_v1.pdf', durum='duzeltme_istendi')
    GeriBildirim.objects.create(
        teslim=t1, yorum='Kabul kriterlerini ekleyin.', karar='duzeltme')
    Teslim.objects.create(
        gorev=gorev, versiyon_no=2, dosya_adi='rapor_v2.pdf', durum='teslim_edildi')
    Bildirim.objects.create(alici=ali, mesaj='Görevinizde düzeltme istendi.')

print('Örnek veri eklendi')