import importlib

from django.test import SimpleTestCase, override_settings

import takip_sistemi.urls


class DosyaErisimTestleri(SimpleTestCase):
    """SVT-5: Yüklenen dosyalar yetkisiz erişime kapalı olmalı"""

    @override_settings(DEBUG=True)
    def test_media_klasoru_dogrudan_sunulmaz(self):
        # Geliştirme modunda bile /media/ için bir adres tanımlı olmamalı
        urls = importlib.reload(takip_sistemi.urls)
        try:
            adresler = [str(p.pattern) for p in urls.urlpatterns]
            self.assertFalse(any(a.lstrip('^').startswith('media') for a in adresler), adresler)
        finally:
            importlib.reload(takip_sistemi.urls)