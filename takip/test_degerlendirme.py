from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Bildirim, GeriBildirim, Gorev, GrupUyesi, ProjeGrubu, Teslim
from .tests import SIFRE, kullanici_olustur


class DegerlendirmeTestleri(TestCase):
    """SVT-4: Danışmanın teslimi değerlendirmesi"""

    def setUp(self):
        self.danisman = kullanici_olustur('elif@test.com', 'danisman', 'Dr. Elif')
        self.diger_danisman = kullanici_olustur('mehmet@test.com', 'danisman', 'Dr. Mehmet')
        self.can = kullanici_olustur('can@test.com', 'ogrenci', 'Can')
        self.grup = ProjeGrubu.objects.create(proje_adi='Akıllı Kampüs', danisman=self.danisman)
        GrupUyesi.objects.create(grup=self.grup, ogrenci=self.can)
        self.gorev = Gorev.objects.create(
            grup=self.grup, baslik='Gereksinim raporu', durum='teslim_edildi',
            son_teslim_tarihi=timezone.now() + timedelta(days=7))
        self.teslim = Teslim.objects.create(gorev=self.gorev, versiyon_no=1, dosya_adi='rapor_v1.pdf')

    def giris(self, kullanici):
        self.client.post(reverse('giris'), {'eposta': kullanici.eposta, 'sifre': SIFRE})

    def degerlendir(self, teslim=None, **veri):
        return self.client.post(reverse('teslim_degerlendir', args=[(teslim or self.teslim).pk]), veri)

    def yenile(self):
        self.teslim.refresh_from_db()
        self.gorev.refresh_from_db()

    def test_k2_k4_onay_ile_teslim_ve_gorev_onaylanir(self):
        self.giris(self.danisman)
        self.degerlendir(karar='onay', not_degeri=85, yorum='Güzel olmuş')
        self.yenile()
        gb = GeriBildirim.objects.get(teslim=self.teslim)
        self.assertEqual((gb.karar, gb.not_degeri), ('onay', 85))
        self.assertEqual(self.teslim.durum, 'onaylandi')
        self.assertEqual(self.gorev.durum, 'onaylandi')
        self.assertTrue(Bildirim.objects.filter(alici=self.can, mesaj__contains='onaylandı').exists())

    def test_k5_duzeltme_kararinda_durum_duzeltme_istendi(self):
        self.giris(self.danisman)
        self.degerlendir(karar='duzeltme', yorum='Kabul kriterlerini ekleyin')
        self.yenile()
        self.assertEqual(self.teslim.durum, 'duzeltme_istendi')
        self.assertEqual(self.gorev.durum, 'duzeltme_istendi')

    def test_duzeltme_yorumsuz_istenemez(self):
        self.giris(self.danisman)
        self.degerlendir(karar='duzeltme', yorum='')
        self.yenile()
        self.assertEqual(self.gorev.durum, 'teslim_edildi')
        self.assertFalse(GeriBildirim.objects.exists())

    def test_k3_0_100_disinda_not_kabul_edilmez(self):
        self.giris(self.danisman)
        self.degerlendir(karar='onay', not_degeri=150)
        self.degerlendir(karar='onay', not_degeri=-5)
        self.assertFalse(GeriBildirim.objects.exists())

    def test_k4_onaylanmis_teslim_tekrar_degerlendirilemez(self):
        self.giris(self.danisman)
        self.degerlendir(karar='onay')
        self.degerlendir(karar='duzeltme', yorum='Fikrimi değiştirdim')
        self.yenile()
        self.assertEqual(GeriBildirim.objects.count(), 1)
        self.assertEqual(self.gorev.durum, 'onaylandi')

    def test_k6_eski_surum_degerlendirilemez_ve_geri_bildirimleri_korunur(self):
        self.giris(self.danisman)
        self.degerlendir(karar='duzeltme', yorum='Birinci yorum')
        self.gorev.refresh_from_db()
        self.gorev.durum = 'teslim_edildi'
        self.gorev.save()
        v2 = Teslim.objects.create(gorev=self.gorev, versiyon_no=2, dosya_adi='rapor_v2.pdf')

        self.degerlendir(teslim=self.teslim, karar='onay')
        self.assertEqual(GeriBildirim.objects.count(), 1)

        self.degerlendir(teslim=v2, karar='onay', yorum='İkinci yorum')
        cevap = self.client.get(reverse('gorev_detay', args=[self.gorev.pk]))
        self.assertContains(cevap, 'Birinci yorum')
        self.assertContains(cevap, 'İkinci yorum')

    def test_baska_danisman_degerlendiremez(self):
        self.giris(self.diger_danisman)
        self.assertEqual(self.degerlendir(karar='onay').status_code, 404)
        self.assertFalse(GeriBildirim.objects.exists())

    def test_ogrenci_degerlendiremez(self):
        self.giris(self.can)
        self.assertEqual(self.degerlendir(karar='onay').status_code, 403)
        self.assertFalse(GeriBildirim.objects.exists())