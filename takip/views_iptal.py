from datetime import timedelta

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Bildirim, GorusmeTalebi
from .views import ogrenci_grubu
from .yetki import rol_gerekli

# Görüşmeye bu süreden az kaldıysa iptal edilemez (varsayım, SVT-23'te teyit edilecek)
IPTAL_SINIRI = timedelta(hours=24)


@rol_gerekli('ogrenci')
@require_POST
def talep_iptal(request, talep_id):
    grup = ogrenci_grubu(request.kullanici)
    # Öğrenci yalnızca kendi grubunun talebini iptal edebilir, diğerleri için 404
    talep = get_object_or_404(
        GorusmeTalebi.objects.select_related('slot', 'slot__danisman'),
        pk=talep_id, grup=grup)

    if talep.durum not in ('beklemede', 'onaylandi'):
        messages.error(request, 'Bu talep iptal edilemez.')
        return redirect('ogrenci_ana')

    if talep.slot.baslangic - timezone.now() < IPTAL_SINIRI:
        messages.error(request, 'Görüşmeye 24 saatten az kaldığı için talep iptal edilemez.')
        return redirect('ogrenci_ana')

    with transaction.atomic():
        onayliydi = talep.durum == 'onaylandi'
        talep.durum = 'iptal'
        talep.save()
        if onayliydi:
            talep.slot.durum = 'bos'
            talep.slot.save()
        Bildirim.objects.create(
            alici=talep.slot.danisman,
            mesaj=f'{grup.proje_adi} grubu "{talep.konu}" görüşme talebini iptal etti.')

    messages.success(request, 'Görüşme talebiniz iptal edildi.')
    return redirect('ogrenci_ana')




