from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import DanismanSecForm, GrupForm, UyeEkleForm
from .models import Bildirim, Gorev, GorusmeTalebi, GrupUyesi, ProjeGrubu
from .yetki import aktif_kullanici, cikis_yap, dogrula, giris_yap, rol_gerekli


def ogrenci_grubu(kullanici):
    """Öğrencinin üye olduğu grubu döndürür, yoksa None."""
    uyelik = GrupUyesi.objects.filter(ogrenci=kullanici).select_related('grup').first()
    return uyelik.grup if uyelik else None


# ---------- Giriş / çıkış ----------

def giris(request):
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
        return render(request, 'takip/giris.html',
                      {'eposta': eposta, 'next': request.POST.get('next', '')}, status=401)

    return render(request, 'takip/giris.html', {'next': request.GET.get('next', '')})


@require_POST
def cikis(request):
    cikis_yap(request)
    messages.success(request, 'Çıkış yaptınız.')
    return redirect('giris')


# ---------- Ana sayfalar ----------

def ana_sayfa(request):
    kullanici = aktif_kullanici(request)
    if kullanici is None:
        return redirect('giris')
    if kullanici.rol == 'danisman':
        return redirect('danisman_ana')
    return redirect('ogrenci_ana')


@rol_gerekli('ogrenci')
def ogrenci_ana(request):
    grup = ogrenci_grubu(request.kullanici)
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


# ---------- Grup yönetimi (SVT-9) ----------

@rol_gerekli('ogrenci')
def grup_olustur(request):
    # Öğrenci aynı anda tek gruba üye olabilir
    if ogrenci_grubu(request.kullanici):
        messages.error(request, 'Zaten bir grubun üyesisiniz.')
        return redirect('grup_yonet')

    form = GrupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            grup = form.save()
            # Oluşturan öğrenci gruba otomatik eklenir
            GrupUyesi.objects.create(grup=grup, ogrenci=request.kullanici)
            if grup.danisman:
                Bildirim.objects.create(
                    alici=grup.danisman,
                    mesaj=f'"{grup.proje_adi}" grubu sizi danışman olarak seçti.')
        messages.success(request, 'Grup oluşturuldu.')
        return redirect('grup_yonet')

    return render(request, 'takip/grup_olustur.html', {'kullanici': request.kullanici, 'form': form})


@rol_gerekli('ogrenci')
def grup_yonet(request):
    grup = ogrenci_grubu(request.kullanici)
    if grup is None:
        return redirect('grup_olustur')

    uye_form = UyeEkleForm(grup=grup)
    danisman_form = DanismanSecForm(instance=grup)

    if request.method == 'POST':
        islem = request.POST.get('islem')

        if islem == 'uye_ekle':
            uye_form = UyeEkleForm(request.POST, grup=grup)
            if uye_form.is_valid():
                GrupUyesi.objects.create(grup=grup, ogrenci=uye_form.ogrenci)
                Bildirim.objects.create(
                    alici=uye_form.ogrenci,
                    mesaj=f'"{grup.proje_adi}" grubuna eklendiniz.')
                messages.success(request, f'{uye_form.ogrenci.ad_soyad} gruba eklendi.')
                return redirect('grup_yonet')

        elif islem == 'danisman_sec':
            danisman_form = DanismanSecForm(request.POST, instance=grup)
            if danisman_form.is_valid():
                grup = danisman_form.save()
                Bildirim.objects.create(
                    alici=grup.danisman,
                    mesaj=f'"{grup.proje_adi}" grubu sizi danışman olarak seçti.')
                messages.success(request, f'Danışman olarak {grup.danisman.ad_soyad} seçildi.')
                return redirect('grup_yonet')

    return render(request, 'takip/grup_yonet.html', {
        'kullanici': request.kullanici,
        'grup': grup,
        'uyeler': grup.uyeler.select_related('ogrenci'),
        'uye_form': uye_form,
        'danisman_form': danisman_form,
    })