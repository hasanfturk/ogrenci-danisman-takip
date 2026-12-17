from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from .forms_degerlendirme import DegerlendirmeForm
from .models import Bildirim, Teslim
from .yetki import rol_gerekli


@rol_gerekli('danisman')
@require_POST
def teslim_degerlendir(request, teslim_id):
    # Danışman yalnızca kendi grubunun teslimini değerlendirebilir, diğerleri için 404
    teslim = get_object_or_404(
        Teslim.objects.select_related('gorev', 'gorev__grup'),
        pk=teslim_id, gorev__grup__danisman=request.kullanici)
    gorev = teslim.gorev
    son_teslim = gorev.teslimler.order_by('-versiyon_no').first()

    if teslim != son_teslim or teslim.durum != 'teslim_edildi' or gorev.durum != 'teslim_edildi':
        messages.error(request, 'Yalnızca değerlendirme bekleyen son teslim değerlendirilebilir.')
        return redirect('gorev_detay', gorev_id=gorev.pk)

    form = DegerlendirmeForm(request.POST)
    if not form.is_valid():
        hatalar = [h for liste in form.errors.values() for h in liste]
        messages.error(request, ' '.join(hatalar))
        return redirect('gorev_detay', gorev_id=gorev.pk)

    yeni_durum = 'onaylandi' if form.cleaned_data['karar'] == 'onay' else 'duzeltme_istendi'
    with transaction.atomic():
        geri_bildirim = form.save(commit=False)
        geri_bildirim.teslim = teslim
        geri_bildirim.save()
        teslim.durum = yeni_durum
        teslim.save()
        gorev.durum = yeni_durum
        gorev.save()
        sonuc = 'onaylandı' if yeni_durum == 'onaylandi' else 'için düzeltme istendi'
        for uye in gorev.grup.uyeler.select_related('ogrenci'):
            Bildirim.objects.create(
                alici=uye.ogrenci,
                mesaj=f'"{gorev.baslik}" görevinin {teslim.versiyon_no}. sürümü {sonuc}.')

    messages.success(request, 'Değerlendirme kaydedildi.')
    return redirect('gorev_detay', gorev_id=gorev.pk)