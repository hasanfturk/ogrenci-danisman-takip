from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .models import Gorev, GorusmeTalebi, ProjeGrubu
from .yetki import aktif_kullanici, cikis_yap, dogrula, giris_yap, rol_gerekli


def giris(request):
    # Zaten giriş yapmışsa ana sayfaya gönder
    if aktif_kullanici(request):
        return redirect('ana_sayfa')

    if request.method == 'POST':
        eposta = request.POST.get('eposta', '')
        sifre = request.POST.get('sifre', '')
        kullanici = dogrula(eposta, sifre)
        if kullanici:
            giris_yap(request, kullanici)
            sonraki = request.POST.get('next', '')
            if sonraki and url_has_allowed_host_and_scheme(sonraki, {request.get_host()}):
                return redirect(sonraki)
            return redirect('ana_sayfa')
        messages.error(request, 'E-posta veya şifre hatalı.')
        return render(request, 'takip/giris.html', {'eposta': eposta, 'next': request.POST.get('next', '')}, status=401)

    return render(request, 'takip/giris.html', {'next': request.GET.get('next', '')})


@require_POST
def cikis(request):
    cikis_yap(request)
    messages.success(request, 'Çıkış yaptınız.')
    return redirect('giris')


def ana_sayfa(request):
    kullanici = aktif_kullanici(request)
    if kullanici is None:
        return redirect('giris')
    if kullanici.rol == 'danisman':
        return redirect('danisman_ana')
    return redirect('ogrenci_ana')


@rol_gerekli('ogrenci')
def ogrenci_ana(request):
    uyelik = getattr(request.kullanici, 'grup_uyeligi', None)
    grup = uyelik.grup if uyelik else None
    gorevler = Gorev.objects.filter(grup=grup).order_by('son_teslim_tarihi') if grup else []
    talepler = GorusmeTalebi.objects.filter(grup=grup).select_related('slot') if grup else []
    return render(request, 'takip/ogrenci_ana.html', {
        'kullanici': request.kullanici, 'grup': grup,
        'gorevler': gorevler, 'talepler': talepler,
    })


@rol_gerekli('danisman')
def danisman_ana(request):
    gruplar = ProjeGrubu.objects.filter(danisman=request.kullanici).prefetch_related('uyeler__ogrenci')
    bekleyen_talepler = GorusmeTalebi.objects.filter(
        slot__danisman=request.kullanici, durum='beklemede').select_related('grup', 'slot')
    return render(request, 'takip/danisman_ana.html', {
        'kullanici': request.kullanici, 'gruplar': gruplar,
        'bekleyen_talepler': bekleyen_talepler,
    })