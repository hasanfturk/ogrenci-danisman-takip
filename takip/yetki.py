"""Giriş, çıkış ve rol tabanlı erişim kontrolü."""
from functools import wraps

from django.contrib.auth.hashers import check_password, make_password
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse

from .models import Kullanici

OTURUM_ANAHTARI = 'kullanici_id'


def sifre_belirle(kullanici, sifre):
    """Şifreyi düz metin değil, hash olarak kaydeder."""
    kullanici.sifre_hash = make_password(sifre)


def dogrula(eposta, sifre):
    """E-posta ve şifre doğruysa kullanıcıyı, değilse None döndürür."""
    kullanici = Kullanici.objects.filter(eposta__iexact=eposta.strip()).first()
    if kullanici and check_password(sifre, kullanici.sifre_hash):
        return kullanici
    return None


def giris_yap(request, kullanici):
    request.session.cycle_key()  # oturum sabitleme saldırısına karşı yeni oturum anahtarı
    request.session[OTURUM_ANAHTARI] = kullanici.kullanici_id


def cikis_yap(request):
    request.session.flush()


def aktif_kullanici(request):
    kullanici_id = request.session.get(OTURUM_ANAHTARI)
    if not kullanici_id:
        return None
    return Kullanici.objects.filter(pk=kullanici_id).first()


def giris_gerekli(view):
    """Giriş yapmamış kullanıcıyı giriş sayfasına yönlendirir."""
    @wraps(view)
    def sarmal(request, *args, **kwargs):
        kullanici = aktif_kullanici(request)
        if kullanici is None:
            return redirect(f"{reverse('giris')}?next={request.path}")
        request.kullanici = kullanici
        return view(request, *args, **kwargs)
    return sarmal


def rol_gerekli(*roller):
    """Sadece belirtilen roldeki kullanıcıların girmesine izin verir, diğerlerine 403 döner."""
    def dekorator(view):
        @wraps(view)
        @giris_gerekli
        def sarmal(request, *args, **kwargs):
            if request.kullanici.rol not in roller:
                raise PermissionDenied('Bu sayfaya erişim yetkiniz yok.')
            return view(request, *args, **kwargs)
        return sarmal
    return dekorator