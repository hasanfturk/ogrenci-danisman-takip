from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.utils import timezone

from takip.models import (Kullanici, ProjeGrubu, GrupUyesi, MusaitlikSlotu,
                          GorusmeTalebi, Gorev, Teslim, GeriBildirim, Bildirim)
from takip.yetki import sifre_belirle

simdi = timezone.now()


def kullanici(eposta, ad_soyad, rol):
    k, _ = Kullanici.objects.get_or_create(
        eposta=eposta, defaults=dict(ad_soyad=ad_soyad, sifre_hash='ornek_hash', rol=rol))
    return k


# Kullanıcılar
dan = kullanici('mehmet@ornek.com', 'Dr. Mehmet Yılmaz', 'danisman')
dan2 = kullanici('elif@ornek.com', 'Dr. Elif Şahin', 'danisman')
ali = kullanici('ali@ornek.com', 'Ali Demir', 'ogrenci')
ayse = kullanici('ayse@ornek.com', 'Ayşe Kaya', 'ogrenci')
can = kullanici('can@ornek.com', 'Can Öztürk', 'ogrenci')         # grubu yok
zeynep = kullanici('zeynep@ornek.com', 'Zeynep Arslan', 'ogrenci')  # grubu yok

# Şifreler (hash olarak saklanır)
for k in (dan, dan2, ali, ayse, can, zeynep):
    if not k.sifre_hash.startswith('pbkdf2_'):
        sifre_belirle(k, 'Sifre123')
        k.save()
        print(f'Şifre atandı: {k.eposta}')

# Grup ve üyeler
grup, _ = ProjeGrubu.objects.get_or_create(
    proje_adi='Öğrenci Danışman Takip Sistemi',
    defaults=dict(aciklama='Bitirme projesi', danisman=dan))
GrupUyesi.objects.get_or_create(grup=grup, ogrenci=ali)
GrupUyesi.objects.get_or_create(grup=grup, ogrenci=ayse)

# Görüşme, görev, teslim, geri bildirim, bildirim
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

# Danışmanın onay bekleyen bir talebi
if not GorusmeTalebi.objects.filter(durum='beklemede').exists():
    slot2 = MusaitlikSlotu.objects.create(
        danisman=dan, baslangic=simdi + timedelta(days=4),
        bitis=simdi + timedelta(days=4, hours=1), durum='bos')
    GorusmeTalebi.objects.create(
        slot=slot2, grup=grup, konu='Diyagram geri bildirimi', durum='beklemede')
    print('Bekleyen görüşme talebi eklendi')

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

print('Örnek veri hazır')
print('Şifre (hepsi): Sifre123')
print('Danışman: mehmet@ornek.com, elif@ornek.com')
print('Gruplu öğrenci: ali@ornek.com, ayse@ornek.com')
print('Grupsuz öğrenci: can@ornek.com, zeynep@ornek.com')