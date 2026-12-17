from django import forms
from django.core.exceptions import ValidationError

from .models import GeriBildirim


class DegerlendirmeForm(forms.ModelForm):
    """Danışmanın teslime not, yorum ve karar verdiği form (SVT-4)."""

    class Meta:
        model = GeriBildirim
        fields = ['karar', 'not_degeri', 'yorum']

    def clean(self):
        veri = super().clean()
        if veri.get('karar') == 'duzeltme' and not (veri.get('yorum') or '').strip():
            raise ValidationError('Düzeltme isterken yorum yazmalısınız.')
        return veri