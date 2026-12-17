from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Bildirim, Gorev, GrupUyesi, ProjeGrubu
from .tests import SIFRE, kullanici_olustur

TARIH = '%Y-%m-%dT%H:%M'


class GorevTestleri(TestCase):
    """SVT-10: Danışmanın görev ataması ve takibi"""

    def setUp(self):
        self.danisman = kullanici_olustur('elif@test.com', 'danisman', 'Dr. Elif')
        self.diger_danisman = kullanici_olustur('mehmet@test.com', 'danisman', 'Dr. Mehmet')
        self.can = kullanici_olustur('can@test.com', 'ogrenci', 'Can')
        self.zeynep = kullanici_olustur('zeynep@test.com', 'ogrenci', 'Zeynep')
        self.grup = ProjeGrubu.objects.create(proje_adi='Akıllı Kampüs', danisman=self.danisman)
        GrupUyesi.objects.create(grup=self.grup, ogrenci=self.can)
        GrupUyesi.objects.create(grup=self.grup, ogrenci=self.zeynep)
        self.yabanci_grup = ProjeGrubu.objects.create(proje_adi='Başka Grup', danisman=self.diger_danisman)

    def giris(self, kullanici):
        self.client.post(reverse('giris'), {'eposta': kullanici.eposta, 'sifre': SIFRE})

    def gorev_gonder(self, grup, baslik='Gereksinim raporu', gun=7):
        tarih = timezone.localtime() + timedelta(days=gun)
        return self.client.post(reverse('gorev_olustur'), {
            'grup': grup.pk, 'baslik': baslik, 'aciklama': 'Açıklama',
            'son_teslim_tarihi': tarih.strftime(TARIH)})

    def test_k1_k3_danisman_gorev_atar_ve_ogrencilere_bildirim_gider(self):
        self.giris(self.danisman)
        self.assertRedirects(self.gorev_gonder(self.grup), reverse('gorevler'))
        gorev = Gorev.objects.get(grup=self.grup)
        self.assertEqual(gorev.durum, 'yapilacak')
        self.assertTrue(Bildirim.objects.filter(alici=self.can, mesaj__contains='Yeni görev').exists())
        self.assertTrue(Bildirim.objects.filter(alici=self.zeynep, mesaj__contains='Yeni görev').exists())

    def test_k2_baslik_bos_ise_gorev_olusmaz(self):
        self.giris(self.danisman)
        self.gorev_gonder(self.grup, baslik='')
        self.assertFalse(Gorev.objects.exists())

    def test_k2_gecmis_tarihli_gorev_olusmaz(self):
        self.giris(self.danisman)
        cevap = self.gorev_gonder(self.grup, gun=-1)
        self.assertContains(cevap, 'Son teslim tarihi gelecekte olmalıdır.')
        self.assertFalse(Gorev.objects.exists())

    def test_k1_baska_danismanin_grubuna_gorev_atanamaz(self):
        self.giris(self.danisman)
        self.gorev_gonder(self.yabanci_grup)
        self.assertFalse(Gorev.objects.exists())

    def test_k4_gorevler_duruma_gore_filtrelenir(self):
        simdi = timezone.now()
        Gorev.objects.create(grup=self.grup, baslik='Bekleyen görev', son_teslim_tarihi=simdi + timedelta(days=3))
        Gorev.objects.create(grup=self.grup, baslik='Onaylı görev', son_teslim_tarihi=simdi + timedelta(days=3),
                             durum='onaylandi')
        self.giris(self.danisman)
        cevap = self.client.get(reverse('gorevler') + '?durum=onaylandi')
        self.assertContains(cevap, 'Onaylı görev')
        self.assertNotContains(cevap, 'Bekleyen görev')

    def test_k5_tarihi_gecmis_onaylanmamis_gorev_gecikmis_gorunur(self):
        dun = timezone.now() - timedelta(days=1)
        Gorev.objects.create(grup=self.grup, baslik='Geç kalan', son_teslim_tarihi=dun)
        Gorev.objects.create(grup=self.grup, baslik='Onaylanmış eski', son_teslim_tarihi=dun, durum='onaylandi')
        self.giris(self.danisman)
        cevap = self.client.get(reverse('gorevler'))
        self.assertContains(cevap, 'Gecikmiş', count=1)

    def test_danisman_baska_danismanin_gorevlerini_goremez(self):
        Gorev.objects.create(grup=self.yabanci_grup, baslik='Gizli görev',
                             son_teslim_tarihi=timezone.now() + timedelta(days=3))
        self.giris(self.danisman)
        self.assertNotContains(self.client.get(reverse('gorevler')), 'Gizli görev')

    def test_k6_ogrenci_yalnizca_kendi_grubunun_gorevlerini_gorur(self):
        simdi = timezone.now()
        Gorev.objects.create(grup=self.grup, baslik='Bizim görev', son_teslim_tarihi=simdi + timedelta(days=3))
        Gorev.objects.create(grup=self.yabanci_grup, baslik='Onların görevi', son_teslim_tarihi=simdi + timedelta(days=3))
        self.giris(self.can)
        cevap = self.client.get(reverse('ogrenci_ana'))
        self.assertContains(cevap, 'Bizim görev')
        self.assertNotContains(cevap, 'Onların görevi')

    def test_ogrenci_gorev_atayamaz(self):
        self.giris(self.can)
        self.assertEqual(self.client.get(reverse('gorev_olustur')).status_code, 403)