from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Bildirim, GorusmeTalebi, GrupUyesi, MusaitlikSlotu, ProjeGrubu
from .tests import SIFRE, kullanici_olustur


class TalepIptalTestleri(TestCase):
    """SVT-7: Görüşme talebi iptali ve 24 saat kuralı"""

    def setUp(self):
        self.danisman = kullanici_olustur('elif@test.com', 'danisman', 'Dr. Elif')
        self.can = kullanici_olustur('can@test.com', 'ogrenci', 'Can')
        self.grup = ProjeGrubu.objects.create(proje_adi='Akıllı Kampüs', danisman=self.danisman)
        GrupUyesi.objects.create(grup=self.grup, ogrenci=self.can)
        self.client.post(reverse('giris'), {'eposta': 'can@test.com', 'sifre': SIFRE})

    def talep(self, durum='beklemede', saat_sonra=48, slot_durum='bos'):
        bas = timezone.now() + timedelta(hours=saat_sonra)
        slot = MusaitlikSlotu.objects.create(
            danisman=self.danisman, baslangic=bas, bitis=bas + timedelta(hours=1), durum=slot_durum)
        return GorusmeTalebi.objects.create(slot=slot, grup=self.grup, konu='Proje planı', durum=durum)

    def iptal(self, talep):
        return self.client.post(reverse('talep_iptal', args=[talep.pk]))

    def test_k1_bekleyen_talep_iptal_edilir(self):
        t = self.talep()
        self.assertRedirects(self.iptal(t), reverse('ogrenci_ana'))
        t.refresh_from_db()
        self.assertEqual(t.durum, 'iptal')

    def test_k2_24_saatten_az_kala_iptal_edilemez(self):
        t = self.talep(saat_sonra=5)
        self.iptal(t)
        t.refresh_from_db()
        self.assertEqual(t.durum, 'beklemede')

    def test_k3_onayli_talep_iptalinde_slot_bosalir(self):
        t = self.talep(durum='onaylandi', slot_durum='dolu')
        self.iptal(t)
        t.refresh_from_db()
        t.slot.refresh_from_db()
        self.assertEqual(t.durum, 'iptal')
        self.assertEqual(t.slot.durum, 'bos')

    def test_k4_iptalde_danismana_bildirim_gider(self):
        self.iptal(self.talep())
        self.assertTrue(Bildirim.objects.filter(alici=self.danisman, mesaj__contains='iptal').exists())

    def test_k5_reddedilmis_talep_iptal_edilemez(self):
        t = self.talep(durum='reddedildi')
        self.iptal(t)
        t.refresh_from_db()
        self.assertEqual(t.durum, 'reddedildi')

    def test_baska_grubun_talebi_iptal_edilemez(self):
        ali = kullanici_olustur('ali@test.com', 'ogrenci', 'Ali')
        diger = ProjeGrubu.objects.create(proje_adi='Diğer', danisman=self.danisman)
        GrupUyesi.objects.create(grup=diger, ogrenci=ali)
        bas = timezone.now() + timedelta(hours=48)
        slot = MusaitlikSlotu.objects.create(danisman=self.danisman, baslangic=bas, bitis=bas + timedelta(hours=1))
        t = GorusmeTalebi.objects.create(slot=slot, grup=diger, konu='Başkası', durum='beklemede')
        self.assertEqual(self.iptal(t).status_code, 404)
        t.refresh_from_db()
        self.assertEqual(t.durum, 'beklemede')