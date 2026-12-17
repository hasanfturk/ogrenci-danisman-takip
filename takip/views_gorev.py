from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone

from .forms_gorev import GorevForm
from .models import Bildirim, Gorev
from .yetki import rol_gerekli


@rol_gerekli('danisman')
def gorevler(request):
    durum = request.GET.get('durum', '')
    liste = Gorev.objects.filter(grup__danisman=request.kullanici).select_related('grup')
    if durum in dict(Gorev.DURUMLAR):
        liste = liste.filter(durum=durum)
    return render(request, 'takip/gorevler.html', {
        'kullanici': request.kullanici,
        'gorevler': liste.order_by('son_teslim_tarihi'),
        'durumlar': Gorev.DURUMLAR,
        'secili_durum': durum,
        'simdi': timezone.now(),
    })


@rol_gerekli('danisman')
def gorev_olustur(request):
    form = GorevForm(request.POST or None, danisman=request.kullanici)
    if request.method == 'POST' and form.is_valid():
        gorev = form.save()  # durum varsayılan olarak 'yapilacak'
        for uye in gorev.grup.uyeler.select_related('ogrenci'):
            Bildirim.objects.create(
                alici=uye.ogrenci,
                mesaj=f'Yeni görev: "{gorev.baslik}" (son teslim {timezone.localtime(gorev.son_teslim_tarihi):%d.%m.%Y %H:%M})')
        messages.success(request, f'"{gorev.baslik}" görevi {gorev.grup.proje_adi} grubuna atandı.')
        return redirect('gorevler')

    return render(request, 'takip/gorev_olustur.html', {'kullanici': request.kullanici, 'form': form})