from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Gorev, GrupUyesi, Kullanici, ProjeGrubu, Teslim
from .yetki import OTURUM_ANAHTARI, sifre_belirle

SIFRE = 'Sifre123'


def kullanici_olustur(eposta, rol, ad='Test Kullanıcı'):
    k = Kullanici(ad_soyad=ad, eposta=eposta, rol=rol)
    sifre_belirle(k, SIFRE)
    k.save()
    return k


class GirisTestleri(TestCase):
    """SVT-42: Kullanıcı girişi ve role göre yönlendirme"""

    def setUp(self):
        self.ogrenci = kullanici_olustur('ogrenci@test.com', 'ogrenci')
        self.danisman = kullanici_olustur('danisman@test.com', 'danisman')

    def giris(self, eposta, sifre=SIFRE):
        return self.client.post(reverse('giris'), {'eposta': eposta, 'sifre': sifre})

    def test_k1_k3_ogrenci_giris_yapar_ve_ogrenci_sayfasina_yonlenir(self):
        cevap = self.giris('ogrenci@test.com')
        self.assertEqual(self.client.session[OTURUM_ANAHTARI], self.ogrenci.pk)
        self.assertRedirects(cevap, reverse('ana_sayfa'), target_status_code=302)
        self.assertRedirects(self.client.get(reverse('ana_sayfa')), reverse('ogrenci_ana'))

    def test_k3_danisman_danisman_sayfasina_yonlenir(self):
        self.giris('danisman@test.com')
        self.assertRedirects(self.client.get(reverse('ana_sayfa')), reverse('danisman_ana'))

    def test_k2_hatali_sifre_ile_giris_yapilamaz(self):
        cevap = self.giris('ogrenci@test.com', 'yanlis')
        self.assertEqual(cevap.status_code, 401)
        self.assertContains(cevap, 'E-posta veya şifre hatalı.', status_code=401)
        self.assertNotIn(OTURUM_ANAHTARI, self.client.session)

    def test_k2_kayitli_olmayan_eposta_ile_giris_yapilamaz(self):
        cevap = self.giris('yok@test.com')
        self.assertEqual(cevap.status_code, 401)

    def test_k4_giris_yapmadan_korumali_sayfaya_girilemez(self):
        cevap = self.client.get(reverse('ogrenci_ana'))
        self.assertRedirects(cevap, f"{reverse('giris')}?next={reverse('ogrenci_ana')}")

    def test_k5_cikistan_sonra_korumali_sayfaya_girilemez(self):
        self.giris('ogrenci@test.com')
        self.client.post(reverse('cikis'))
        cevap = self.client.get(reverse('ogrenci_ana'))
        self.assertEqual(cevap.status_code, 302)
        self.assertIn(reverse('giris'), cevap.url)

    def test_k6_sifre_hash_olarak_saklanir(self):
        self.ogrenci.refresh_from_db()
        self.assertNotEqual(self.ogrenci.sifre_hash, SIFRE)
        self.assertTrue(self.ogrenci.sifre_hash.startswith('pbkdf2_'))


class YetkilendirmeTestleri(TestCase):
    """SVT-5: Rol tabanlı yetkilendirme"""

    def setUp(self):
        kullanici_olustur('ogrenci@test.com', 'ogrenci')
        kullanici_olustur('danisman@test.com', 'danisman')

    def test_ogrenci_danisman_sayfasina_giremez(self):
        self.client.post(reverse('giris'), {'eposta': 'ogrenci@test.com', 'sifre': SIFRE})
        self.assertEqual(self.client.get(reverse('danisman_ana')).status_code, 403)

    def test_danisman_ogrenci_sayfasina_giremez(self):
        self.client.post(reverse('giris'), {'eposta': 'danisman@test.com', 'sifre': SIFRE})
        self.assertEqual(self.client.get(reverse('ogrenci_ana')).status_code, 403)


class GrupKuraliTestleri(TestCase):
    """SVT-9: Grup en fazla 2 öğrenci içerebilir"""

    def test_gruba_ucuncu_ogrenci_eklenemez(self):
        grup = ProjeGrubu.objects.create(proje_adi='Test projesi')
        for i in range(2):
            GrupUyesi.objects.create(grup=grup, ogrenci=kullanici_olustur(f'o{i}@test.com', 'ogrenci'))
        ucuncu = kullanici_olustur('o3@test.com', 'ogrenci')
        with self.assertRaises(ValidationError):
            GrupUyesi.objects.create(grup=grup, ogrenci=ucuncu)


class TeslimDosyaTestleri(TestCase):
    """SVT-11: Teslimde dosya türü kontrolü"""

    def test_exe_dosyasi_reddedilir(self):
        grup = ProjeGrubu.objects.create(proje_adi='Test projesi')
        gorev = Gorev.objects.create(grup=grup, baslik='Rapor', son_teslim_tarihi=timezone.now())
        teslim = Teslim(gorev=gorev, versiyon_no=1, dosya=ContentFile(b'x', name='virus.exe'))
        with self.assertRaises(ValidationError):
            teslim.full_clean()