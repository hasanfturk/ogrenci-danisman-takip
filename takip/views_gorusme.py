from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms_gorusme import RetForm, SlotForm, TalepForm
from .models import Bildirim, GorusmeTalebi, MusaitlikSlotu
from .views import ogrenci_grubu
from .yetki import rol_gerekli


def gruba_bildir(grup, mesaj):
    for uye in grup.uyeler.select_related('ogrenci'):
        Bildirim.objects.create(alici=uye.ogrenci, mesaj=mesaj)


def _reddet(talep, gerekce):
    talep.durum = 'reddedildi'
    talep.ret_gerekcesi = gerekce
    talep.save()
    gruba_bildir(talep.grup, f'"{talep.konu}" görüşme talebiniz reddedildi. Gerekçe: {gerekce}')


# ---------- Danışman (SVT-2) ----------

@rol_gerekli('danisman')
def slotlar(request):
    form = SlotForm(request.POST or None, danisman=request.kullanici)
    if request.method == 'POST' and form.is_valid():
        slot = form.save(commit=False)
        slot.danisman = request.kullanici
        slot.save()
        messages.success(request, 'Müsaitlik saati eklendi.')
        return redirect('slotlar')

    liste = MusaitlikSlotu.objects.filter(danisman=request.kullanici).order_by('-baslangic')
    return render(request, 'takip/slotlar.html', {
        'kullanici': request.kullanici, 'form': form, 'slotlar': liste,
    })


@rol_gerekli('danisman')
@require_POST
def slot_iptal(request, slot_id):
    # Danışman yalnızca kendi slotunu iptal edebilir, başkasınınki için 404 döner
    slot = get_object_or_404(MusaitlikSlotu, pk=slot_id, danisman=request.kullanici)
    if slot.durum != 'bos':
        messages.error(request, 'Yalnızca boş saatler iptal edilebilir.')
        return redirect('slotlar')

    with transaction.atomic():
        slot.durum = 'iptal'
        slot.save()
        for talep in slot.talepler.filter(durum='beklemede').select_related('grup'):
            _reddet(talep, 'Danışman bu saati iptal etti.')
    messages.success(request, 'Müsaitlik saati iptal edildi.')
    return redirect('slotlar')


@rol_gerekli('danisman')
@require_POST
def talep_onayla(request, talep_id):
    talep = get_object_or_404(
        GorusmeTalebi.objects.select_related('slot', 'grup'),
        pk=talep_id, slot__danisman=request.kullanici)
    if talep.durum != 'beklemede':
        messages.error(request, 'Bu talep artık beklemede değil.')
        return redirect('danisman_ana')

    with transaction.atomic():
        talep.durum = 'onaylandi'
        talep.save()
        talep.slot.durum = 'dolu'
        talep.slot.save()
        gruba_bildir(talep.grup, f'"{talep.konu}" görüşme talebiniz onaylandı.')
        # Aynı saate gelen diğer bekleyen talepler otomatik reddedilir
        for diger in talep.slot.talepler.filter(durum='beklemede').exclude(pk=talep.pk).select_related('grup'):
            _reddet(diger, 'Bu saat başka bir gruba verildi.')

    messages.success(request, f'{talep.grup.proje_adi} grubunun talebi onaylandı.')
    return redirect('danisman_ana')


@rol_gerekli('danisman')
@require_POST
def talep_reddet(request, talep_id):
    talep = get_object_or_404(
        GorusmeTalebi.objects.select_related('grup'),
        pk=talep_id, slot__danisman=request.kullanici)
    if talep.durum != 'beklemede':
        messages.error(request, 'Bu talep artık beklemede değil.')
        return redirect('danisman_ana')

    form = RetForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Reddetmek için gerekçe yazmalısınız.')
        return redirect('danisman_ana')

    _reddet(talep, form.cleaned_data['gerekce'])
    messages.success(request, f'{talep.grup.proje_adi} grubunun talebi reddedildi.')
    return redirect('danisman_ana')


# ---------- Öğrenci (SVT-1) ----------

@rol_gerekli('ogrenci')
def gorusme_talep(request):
    grup = ogrenci_grubu(request.kullanici)
    if grup is None:
        messages.error(request, 'Önce bir gruba katılmalısınız.')
        return redirect('grup_olustur')
    if grup.danisman is None:
        messages.error(request, 'Görüşme talebi için önce grubunuza danışman seçmelisiniz.')
        return redirect('grup_yonet')

    form = TalepForm(request.POST or None, grup=grup)
    if request.method == 'POST' and form.is_valid():
        talep = GorusmeTalebi.objects.create(
            slot=form.cleaned_data['slot'], grup=grup,
            konu=form.cleaned_data['konu'], durum='beklemede')
        Bildirim.objects.create(
            alici=grup.danisman,
            mesaj=f'{grup.proje_adi} grubundan yeni görüşme talebi: "{talep.konu}"')
        messages.success(request, 'Görüşme talebiniz gönderildi.')
        return redirect('ogrenci_ana')

    return render(request, 'takip/gorusme_talep.html', {
        'kullanici': request.kullanici, 'grup': grup, 'form': form,
    })
