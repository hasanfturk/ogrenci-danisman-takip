from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import GorusmeTalebi, MusaitlikSlotu

TARIH_GIRISI = forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M')


class SlotForm(forms.ModelForm):
    """Danışmanın müsaitlik saati eklediği form (SVT-2)."""

    class Meta:
        model = MusaitlikSlotu
        fields = ['baslangic', 'bitis']
        labels = {'baslangic': 'Başlangıç', 'bitis': 'Bitiş'}
        widgets = {'baslangic': TARIH_GIRISI, 'bitis': TARIH_GIRISI}

    def __init__(self, *args, danisman=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.danisman = danisman

    def clean_baslangic(self):
        baslangic = self.cleaned_data['baslangic']
        if baslangic <= timezone.now():
            raise ValidationError('Başlangıç zamanı gelecekte olmalıdır.')
        return baslangic

    def clean(self):
        veri = super().clean()
        baslangic, bitis = veri.get('baslangic'), veri.get('bitis')
        if baslangic and bitis:
            if bitis <= baslangic:
                raise ValidationError('Bitiş, başlangıçtan sonra olmalıdır.')
            cakisan = MusaitlikSlotu.objects.filter(
                danisman=self.danisman, baslangic__lt=bitis, bitis__gt=baslangic,
            ).exclude(durum='iptal')
            if cakisan.exists():
                raise ValidationError('Bu zaman aralığında başka bir müsaitlik saatiniz var.')
        return veri


class TalepForm(forms.Form):
    """Öğrencinin görüşme talebi oluşturduğu form (SVT-1)."""

    slot = forms.ModelChoiceField(
        queryset=MusaitlikSlotu.objects.none(), label='Uygun saat', empty_label='Saat seçin')
    konu = forms.CharField(max_length=200, label='Görüşme konusu')

    def __init__(self, *args, grup=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.grup = grup
        # Sadece grubun danışmanına ait, boş ve ileri tarihli slotlar seçilebilir
        self.fields['slot'].queryset = MusaitlikSlotu.objects.filter(
            danisman=grup.danisman, durum='bos', baslangic__gt=timezone.now(),
        ).order_by('baslangic')
        self.fields['slot'].label_from_instance = lambda s: (
            f'{timezone.localtime(s.baslangic):%d.%m.%Y %H:%M} – '
            f'{timezone.localtime(s.bitis):%H:%M}')

    def clean_slot(self):
        slot = self.cleaned_data['slot']
        if GorusmeTalebi.objects.filter(
                slot=slot, grup=self.grup, durum__in=['beklemede', 'onaylandi']).exists():
            raise ValidationError('Bu saat için zaten bir talebiniz var.')
        return slot


class RetForm(forms.Form):
    """Danışmanın talebi reddederken gerekçe yazdığı form (SVT-2)."""

    gerekce = forms.CharField(max_length=500, label='Ret gerekçesi')

    