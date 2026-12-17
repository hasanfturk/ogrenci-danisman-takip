import os

from django.contrib import messages
from django.db import transaction
from django.db.models import Max
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms_teslim import TeslimForm
from .models import Bildirim, Gorev, GrupUyesi, Teslim
from .yetki import giris_gerekli


def erisebilir(kullanici, gorev):
    """Danışman kendi grubunun, öğrenci kendi grubunun görevine erişebilir."""
    if kullanici.rol == 'danisman':
        return gorev.grup.danisman_id == kullanici.pk
    return GrupUyesi.objects.filter(grup=gorev.grup, ogrenci=kullanici).exists()


@giris_gerekli
def gorev_detay(request, gorev_id):
    gorev = get_object_or_404(Gorev.objects.select_related('grup', 'grup__danisman'), pk=gorev_id)
    # Yetkisi olmayan kullanıcı görevin varlığını bile göremez
    if not erisebilir(request.kullanici, gorev):
        raise Http404

    # Teslim yalnızca öğrenci tarafından, "yapılacak" ya da "düzeltme istendi" durumunda yapılabilir
    teslim_edilebilir = (request.kullanici.rol == 'ogrenci'
                         and gorev.durum in ('yapilacak', 'duzeltme_istendi'))
    form = TeslimForm(request.POST or None, request.FILES or None) if teslim_edilebilir else None

    if request.method == 'POST':
        if not teslim_edilebilir:
            messages.error(request, 'Bu göreve şu anda teslim yapılamaz.')
            return redirect('gorev_detay', gorev_id=gorev.pk)
        if form.is_valid():
            dosya = form.cleaned_data['dosya']
            with transaction.atomic():
                son = gorev.teslimler.aggregate(m=Max('versiyon_no'))['m'] or 0
                teslim = Teslim(gorev=gorev, versiyon_no=son + 1, dosya_adi=dosya.name)
                teslim.dosya = dosya
                teslim.save()
                gorev.durum = 'teslim_edildi'
                gorev.save()
                if gorev.grup.danisman:
                    Bildirim.objects.create(
                        alici=gorev.grup.danisman,
                        mesaj=f'{gorev.grup.proje_adi} grubu "{gorev.baslik}" görevine teslim yaptı (sürüm {teslim.versiyon_no}).')
            messages.success(request, f'Teslim alındı (sürüm {teslim.versiyon_no}).')
            return redirect('gorev_detay', gorev_id=gorev.pk)

    teslimler = gorev.teslimler.prefetch_related('geri_bildirimler').order_by('-versiyon_no')
    return render(request, 'takip/gorev_detay.html', {
        'kullanici': request.kullanici,
        'gorev': gorev,
        'teslimler': teslimler,
        'form': form,
        'teslim_edilebilir': teslim_edilebilir,
        'simdi': timezone.now(),
    })


@giris_gerekli
def teslim_indir(request, teslim_id):
    teslim = get_object_or_404(Teslim.objects.select_related('gorev__grup'), pk=teslim_id)
    if not erisebilir(request.kullanici, teslim.gorev) or not teslim.dosya:
        raise Http404
    ad = teslim.dosya_adi or os.path.basename(teslim.dosya.name)
    return FileResponse(teslim.dosya.open('rb'), as_attachment=True, filename=ad)