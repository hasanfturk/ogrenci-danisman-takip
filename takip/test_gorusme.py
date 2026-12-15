from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Bildirim, GorusmeTalebi, GrupUyesi, MusaitlikSlotu, ProjeGrubu
from .tests import SIFRE, kullanici_olustur

TARIH = '%Y-%m-%dT%H:%M'


class GorusmeTemel(TestCase):
    def setUp(self):
        self.danisman = kullanici_olustur('elif@test.com', 'danisman', 'Dr. Elif')
        self.diger_danisman = kullanici_olustur('mehmet@test.com', 'danisman', 'Dr. Mehmet')
        self.can = kullanici_olustur('can@test.com', 'ogrenci', 'Can')
        self.grup = ProjeGrubu.objects.create(proje_adi='Akıllı Kampüs', danisman=self.danisman)
        GrupUyesi.objects.create(grup=self.grup, ogrenci=self.can)
        yarin = timezone.now() + timedelta(days=1)
        self.slot = MusaitlikSlotu.objects.create(
            danisman=self.danisman, baslangic=yarin, bitis=yarin + timedelta(hours=1))

    def giris(self, kullanici):
        self.client.post(reverse('giris'), {'eposta': kullanici.eposta, 'sifre': SIFRE})

    def talep_olustur(self, durum='beklemede', slot=None):
        return GorusmeTalebi.objects.create(
            slot=slot or self.slot, grup=self.grup, konu='Proje planı', durum=durum)


class SlotTestleri(GorusmeTemel):
    """SVT-2: Danışmanın müsaitlik saati tanımlaması"""

    def slot_ekle(self, baslangic, bitis):
        return self.client.post(reverse('slotlar'), {
            'baslangic': baslangic.strftime(TARIH), 'bitis': bitis.strftime(TARIH)})

    def test_k1_danisman_slot_ekler(self):
        self.giris(self.danisman)
        bas = timezone.localtime() + timedelta(days=3)
        self.assertRedirects(self.slot_ekle(bas, bas + timedelta(hours=1)), reverse('slotlar'))
        self.assertEqual(MusaitlikSlotu.objects.filter(danisman=self.danisman).count(), 2)

    def test_k2_bitis_baslangictan_once_olamaz(self):
        self.giris(self.danisman)
        bas = timezone.localtime() + timedelta(days=3)
        cevap = self.slot_ekle(bas, bas - timedelta(hours=1))
        self.assertContains(cevap, 'Bitiş, başlangıçtan sonra olmalıdır.')

    def test_gecmis_tarihli_slot_eklenemez(self):
        self.giris(self.danisman)
        bas = timezone.localtime() - timedelta(days=1)
        cevap = self.slot_ekle(bas, bas + timedelta(hours=1))
        self.assertContains(cevap, 'Başlangıç zamanı gelecekte olmalıdır.')

    def test_cakisan_slot_eklenemez(self):
        self.giris(self.danisman)
        bas = timezone.localtime(self.slot.baslangic) + timedelta(minutes=30)
        cevap = self.slot_ekle(bas, bas + timedelta(hours=1))
        self.assertContains(cevap, 'başka bir müsaitlik saatiniz var')


class TalepOlusturmaTestleri(GorusmeTemel):
    """SVT-1: Öğrencinin görüşme talebi oluşturması"""

    def test_k1_k2_ogrenci_bos_slota_talep_olusturur(self):
        self.giris(self.can)
        cevap = self.client.post(reverse('gorusme_talep'), {'slot': self.slot.pk, 'konu': 'Proje planı'})
        self.assertRedirects(cevap, reverse('ogrenci_ana'))
        talep = GorusmeTalebi.objects.get(grup=self.grup)
        self.assertEqual(talep.durum, 'beklemede')
        self.assertTrue(Bildirim.objects.filter(alici=self.danisman).exists())

    def test_k3_konu_bos_ise_talep_olusmaz(self):
        self.giris(self.can)
        self.client.post(reverse('gorusme_talep'), {'slot': self.slot.pk, 'konu': ''})
        self.assertFalse(GorusmeTalebi.objects.exists())

    def test_k4_dolu_slota_talep_olusturulamaz(self):
        self.slot.durum = 'dolu'
        self.slot.save()
        self.giris(self.can)
        self.client.post(reverse('gorusme_talep'), {'slot': self.slot.pk, 'konu': 'Proje planı'})
        self.assertFalse(GorusmeTalebi.objects.exists())

    def test_k5_grubu_olmayan_ogrenci_talep_olusturamaz(self):
        deniz = kullanici_olustur('deniz@test.com', 'ogrenci', 'Deniz')
        self.giris(deniz)
        cevap = self.client.get(reverse('gorusme_talep'))
        self.assertRedirects(cevap, reverse('grup_olustur'))

    def test_baska_danismanin_slotuna_talep_olusturulamaz(self):
        yarin = timezone.now() + timedelta(days=1)
        yabanci = MusaitlikSlotu.objects.create(
            danisman=self.diger_danisman, baslangic=yarin, bitis=yarin + timedelta(hours=1))
        self.giris(self.can)
        self.client.post(reverse('gorusme_talep'), {'slot': yabanci.pk, 'konu': 'Proje planı'})
        self.assertFalse(GorusmeTalebi.objects.exists())

    def test_ayni_slota_ikinci_talep_acilamaz(self):
        self.talep_olustur()
        self.giris(self.can)
        cevap = self.client.post(reverse('gorusme_talep'), {'slot': self.slot.pk, 'konu': 'Tekrar'})
        self.assertContains(cevap, 'Bu saat için zaten bir talebiniz var.')


class TalepYonetimTestleri(GorusmeTemel):
    """SVT-2: Danışmanın talebi onaylaması veya reddetmesi"""

    def test_k4_onaylanan_talep_ve_slot_guncellenir(self):
        talep = self.talep_olustur()
        self.giris(self.danisman)
        self.client.post(reverse('talep_onayla', args=[talep.pk]))
        talep.refresh_from_db()
        self.slot.refresh_from_db()
        self.assertEqual(talep.durum, 'onaylandi')
        self.assertEqual(self.slot.durum, 'dolu')

    def test_k5_gerekcesiz_ret_yapilamaz(self):
        talep = self.talep_olustur()
        self.giris(self.danisman)
        self.client.post(reverse('talep_reddet', args=[talep.pk]), {'gerekce': ''})
        talep.refresh_from_db()
        self.assertEqual(talep.durum, 'beklemede')

    def test_k5_k6_gerekceli_ret_ve_bildirim(self):
        talep = self.talep_olustur()
        self.giris(self.danisman)
        self.client.post(reverse('talep_reddet', args=[talep.pk]), {'gerekce': 'Toplantım var'})
        talep.refresh_from_db()
        self.assertEqual(talep.durum, 'reddedildi')
        self.assertEqual(talep.ret_gerekcesi, 'Toplantım var')
        self.assertTrue(Bildirim.objects.filter(alici=self.can, mesaj__contains='reddedildi').exists())

    def test_k3_danisman_baskasinin_talebini_onaylayamaz(self):
        talep = self.talep_olustur()
        self.giris(self.diger_danisman)
        cevap = self.client.post(reverse('talep_onayla', args=[talep.pk]))
        self.assertEqual(cevap.status_code, 404)
        talep.refresh_from_db()
        self.assertEqual(talep.durum, 'beklemede')

    def test_ogrenci_talep_onaylayamaz(self):
        talep = self.talep_olustur()
        self.giris(self.can)
        self.assertEqual(self.client.post(reverse('talep_onayla', args=[talep.pk])).status_code, 403)

    def test_slot_iptalinde_bekleyen_talep_reddedilir(self):
        talep = self.talep_olustur()
        self.giris(self.danisman)
        self.client.post(reverse('slot_iptal', args=[self.slot.pk]))
        talep.refresh_from_db()
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.durum, 'iptal')
        self.assertEqual(talep.durum, 'reddedildi')