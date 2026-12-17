from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Gorev, ProjeGrubu


class GorevForm(forms.ModelForm):
    """Danışmanın gruba görev atadığı form (SVT-10)."""

    class Meta:
        model = Gorev
        fields = ['grup', 'baslik', 'aciklama', 'son_teslim_tarihi']
        labels = {
            'grup': 'Grup',
            'baslik': 'Başlık',
            'aciklama': 'Açıklama',
            'son_teslim_tarihi': 'Son teslim tarihi',
        }
        widgets = {
            'aciklama': forms.Textarea(attrs={'rows': 3}),
            'son_teslim_tarihi': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        }

    def __init__(self, *args, danisman=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Danışman yalnızca sorumlu olduğu gruplara görev atayabilir
        self.fields['grup'].queryset = ProjeGrubu.objects.filter(danisman=danisman).order_by('proje_adi')
        self.fields['grup'].empty_label = 'Grup seçin'

    def clean_son_teslim_tarihi(self):
        tarih = self.cleaned_data['son_teslim_tarihi']
        if tarih <= timezone.now():
            raise ValidationError('Son teslim tarihi gelecekte olmalıdır.')
        return tarih