import shutil
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Bildirim, Gorev, GrupUyesi, ProjeGrubu, Teslim
from .tests import SIFRE, kullanici_olustur

GECICI_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=GECICI_MEDIA)
class TeslimTestleri(TestCase):
    """SVT-11: Dosya yükleyerek teslim"""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(GECICI_MEDIA, ignore_errors=True)

    def setUp(self):
        self.danisman = kullanici_olustur('elif@test.com', 'danisman', 'Dr. Elif')
        self.can = kullanici_olustur('can@test.com', 'ogrenci', 'Can')
        self.ali = kullanici_olustur('ali@test.com', 'ogrenci', 'Ali')
        self.grup = ProjeGrubu.objects.create(proje_adi='Akıllı Kampüs', danisman=self.danisman)
        GrupUyesi.objects.create(grup=self.grup, ogrenci=self.can)
        diger = ProjeGrubu.objects.create(proje_adi='Başka Grup', danisman=self.danisman)
        GrupUyesi.objects.create(grup=diger, ogrenci=self.ali)
        self.gorev = Gorev.objects.create(
            grup=self.grup, baslik='Gereksinim raporu',
            son_teslim_tarihi=timezone.now() + timedelta(days=7))

    def giris(self, kullanici):
        self.client.post(reverse('giris'), {'eposta': kullanici.eposta, 'sifre': SIFRE})

    def yukle(self, ad='rapor.txt', icerik=b'Gereksinim raporu'):
        dosya = SimpleUploadedFile(ad, icerik)
        return self.client.post(reverse('gorev_detay', args=[self.gorev.pk]), {'dosya': dosya})

    def test_k1_k4_ilk_teslim_surum_1_ve_gorev_teslim_edildi(self):
        self.giris(self.can)
        self.yukle()
        teslim = Teslim.objects.get(gorev=self.gorev)
        self.gorev.refresh_from_db()
        self.assertEqual(teslim.versiyon_no, 1)
        self.assertEqual(teslim.dosya_adi, 'rapor.txt')
        self.assertGreater(teslim.dosya_boyutu, 0)
        self.assertEqual(self.gorev.durum, 'teslim_edildi')
        self.assertTrue(Bildirim.objects.filter(alici=self.danisman, mesaj__contains='teslim yaptı').exists())

    def test_k2_izin_verilmeyen_dosya_turu_reddedilir(self):
        self.giris(self.can)
        self.yukle(ad='virus.exe')
        self.assertFalse(Teslim.objects.exists())

    def test_k3_10_mbtan_buyuk_dosya_reddedilir(self):
        self.giris(self.can)
        cevap = self.yukle(icerik=b'x' * (10 * 1024 * 1024 + 1))
        self.assertContains(cevap, 'en fazla 10 MB')
        self.assertFalse(Teslim.objects.exists())

    def test_k5_duzeltme_sonrasi_surum_artar_eski_silinmez(self):
        self.giris(self.can)
        self.yukle(ad='v1.txt')
        self.gorev.refresh_from_db()
        self.gorev.durum = 'duzeltme_istendi'
        self.gorev.save()
        self.yukle(ad='v2.txt')
        surumler = list(Teslim.objects.filter(gorev=self.gorev).order_by('versiyon_no')
                        .values_list('versiyon_no', 'dosya_adi'))
        self.assertEqual(surumler, [(1, 'v1.txt'), (2, 'v2.txt')])

    def test_k6_onaylanmis_goreve_teslim_yapilamaz(self):
        self.gorev.durum = 'onaylandi'
        self.gorev.save()
        self.giris(self.can)
        self.yukle()
        self.assertFalse(Teslim.objects.exists())

    def test_inceleme_bekleyen_goreve_yeniden_teslim_yapilamaz(self):
        self.giris(self.can)
        self.yukle()
        self.yukle(ad='ikinci.txt')
        self.assertEqual(Teslim.objects.count(), 1)

    def test_k8_baska_grubun_ogrencisi_gorevi_goremez_ve_teslim_yapamaz(self):
        self.giris(self.ali)
        self.assertEqual(self.client.get(reverse('gorev_detay', args=[self.gorev.pk])).status_code, 404)
        self.assertEqual(self.yukle().status_code, 404)
        self.assertFalse(Teslim.objects.exists())

    def test_k8_baska_grubun_ogrencisi_dosyayi_indiremez(self):
        self.giris(self.can)
        self.yukle()
        teslim = Teslim.objects.get()
        self.client.post(reverse('cikis'))
        self.giris(self.ali)
        self.assertEqual(self.client.get(reverse('teslim_indir', args=[teslim.pk])).status_code, 404)

    def test_k9_ogrenci_ve_danisman_dosyayi_indirebilir(self):
        self.giris(self.can)
        self.yukle(icerik=b'icerik')
        teslim = Teslim.objects.get()
        cevap = self.client.get(reverse('teslim_indir', args=[teslim.pk]))
        self.assertEqual(b''.join(cevap.streaming_content), b'icerik')
        self.client.post(reverse('cikis'))
        self.giris(self.danisman)
        self.assertEqual(self.client.get(reverse('teslim_indir', args=[teslim.pk])).status_code, 200)

    def test_danisman_teslim_yapamaz(self):
        self.giris(self.danisman)
        self.yukle()
        self.assertFalse(Teslim.objects.exists())

    def test_giris_yapmadan_dosya_indirilemez(self):
        self.giris(self.can)
        self.yukle()
        teslim = Teslim.objects.get()
        self.client.post(reverse('cikis'))
        cevap = self.client.get(reverse('teslim_indir', args=[teslim.pk]))
        self.assertEqual(cevap.status_code, 302)