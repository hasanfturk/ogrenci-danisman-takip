from django.test import TestCase
from django.urls import reverse

from .models import Bildirim, GrupUyesi, ProjeGrubu
from .tests import SIFRE, kullanici_olustur


class GrupOlusturmaTestleri(TestCase):
    """SVT-9: Öğrenci proje grubu oluşturma"""

    def setUp(self):
        self.can = kullanici_olustur('can@test.com', 'ogrenci', 'Can')
        self.zeynep = kullanici_olustur('zeynep@test.com', 'ogrenci', 'Zeynep')
        self.ali = kullanici_olustur('ali@test.com', 'ogrenci', 'Ali')
        self.danisman = kullanici_olustur('danisman@test.com', 'danisman', 'Dr. Danışman')

    def giris(self, kullanici):
        self.client.post(reverse('giris'), {'eposta': kullanici.eposta, 'sifre': SIFRE})

    def grup_kur(self, *ogrenciler, ad='Mevcut grup'):
        grup = ProjeGrubu.objects.create(proje_adi=ad)
        for o in ogrenciler:
            GrupUyesi.objects.create(grup=grup, ogrenci=o)
        return grup

    def test_k1_grup_olusturulur_ve_olusturan_uye_olur(self):
        self.giris(self.can)
        cevap = self.client.post(reverse('grup_olustur'), {'proje_adi': 'Akıllı Kampüs', 'aciklama': 'Deneme'})
        self.assertRedirects(cevap, reverse('grup_yonet'))
        grup = ProjeGrubu.objects.get(proje_adi='Akıllı Kampüs')
        self.assertTrue(GrupUyesi.objects.filter(grup=grup, ogrenci=self.can).exists())

    def test_k2_proje_adi_bos_ise_grup_olusmaz(self):
        self.giris(self.can)
        cevap = self.client.post(reverse('grup_olustur'), {'proje_adi': ''})
        self.assertEqual(cevap.status_code, 200)
        self.assertIn('proje_adi', cevap.context['form'].errors)
        self.assertFalse(ProjeGrubu.objects.exists())

    def test_k3_dolu_gruba_ucuncu_ogrenci_eklenemez(self):
        self.grup_kur(self.can, self.zeynep)
        self.giris(self.can)
        cevap = self.client.post(reverse('grup_yonet'), {'islem': 'uye_ekle', 'eposta': 'ali@test.com'})
        self.assertContains(cevap, 'Bir grup en fazla 2 öğrenci içerebilir.')
        self.assertFalse(GrupUyesi.objects.filter(ogrenci=self.ali).exists())

    def test_k4_grubu_olan_ogrenci_yeni_grup_olusturamaz(self):
        self.grup_kur(self.can)
        self.giris(self.can)
        cevap = self.client.post(reverse('grup_olustur'), {'proje_adi': 'İkinci grup'})
        self.assertRedirects(cevap, reverse('grup_yonet'))
        self.assertFalse(ProjeGrubu.objects.filter(proje_adi='İkinci grup').exists())

    def test_k4_baska_grubun_uyesi_eklenemez(self):
        self.grup_kur(self.ali, ad='Ali grubu')
        self.grup_kur(self.can)
        self.giris(self.can)
        cevap = self.client.post(reverse('grup_yonet'), {'islem': 'uye_ekle', 'eposta': 'ali@test.com'})
        self.assertContains(cevap, 'Bu öğrenci zaten bir grubun üyesi.')

    def test_k3_ikinci_ogrenci_eklenir_ve_bildirim_gider(self):
        grup = self.grup_kur(self.can)
        self.giris(self.can)
        self.client.post(reverse('grup_yonet'), {'islem': 'uye_ekle', 'eposta': 'zeynep@test.com'})
        self.assertEqual(grup.uyeler.count(), 2)
        self.assertTrue(Bildirim.objects.filter(alici=self.zeynep).exists())

    def test_k5_grup_danismansiz_olusur_danisman_sonradan_secilir(self):
        self.giris(self.can)
        self.client.post(reverse('grup_olustur'), {'proje_adi': 'Akıllı Kampüs'})
        grup = ProjeGrubu.objects.get(proje_adi='Akıllı Kampüs')
        self.assertIsNone(grup.danisman)

        self.client.post(reverse('grup_yonet'), {'islem': 'danisman_sec', 'danisman': self.danisman.pk})
        grup.refresh_from_db()
        self.assertEqual(grup.danisman, self.danisman)
        self.assertTrue(Bildirim.objects.filter(alici=self.danisman).exists())

    def test_k6_ogrenci_danisman_olarak_secilemez(self):
        grup = self.grup_kur(self.can)
        self.giris(self.can)
        self.client.post(reverse('grup_yonet'), {'islem': 'danisman_sec', 'danisman': self.zeynep.pk})
        grup.refresh_from_db()
        self.assertIsNone(grup.danisman)

    def test_k6_danisman_gruba_uye_olarak_eklenemez(self):
        self.grup_kur(self.can)
        self.giris(self.can)
        cevap = self.client.post(reverse('grup_yonet'), {'islem': 'uye_ekle', 'eposta': 'danisman@test.com'})
        self.assertContains(cevap, 'Yalnızca öğrenciler gruba eklenebilir.')

    def test_danisman_grup_sayfalarina_giremez(self):
        self.giris(self.danisman)
        self.assertEqual(self.client.get(reverse('grup_olustur')).status_code, 403)
        self.assertEqual(self.client.get(reverse('grup_yonet')).status_code, 403)