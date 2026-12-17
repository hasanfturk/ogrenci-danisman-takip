from django import forms
from django.core.validators import FileExtensionValidator

from .models import IZINLI_UZANTILAR, dosya_boyutu_kontrol


class TeslimForm(forms.Form):
    """Öğrencinin göreve dosya yüklediği form (SVT-11)."""

    dosya = forms.FileField(
        label='Dosya',
        validators=[FileExtensionValidator(IZINLI_UZANTILAR), dosya_boyutu_kontrol],
        help_text='pdf, docx, doc, zip, pptx, xlsx veya txt · en fazla 10 MB',
    )