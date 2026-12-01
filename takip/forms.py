from django import forms
from django.core.exceptions import ValidationError

from .models import GrupUyesi, Kullanici, ProjeGrubu


def danisman_listesi():
    return Kullanici.objects.filter(rol='danisman').order_by('ad_soyad')


class GrupForm(forms.ModelForm):
    """Öğrencinin yeni grup oluşturduğu form."""

    class Meta:
        model = ProjeGrubu
        fields = ['proje_adi', 'aciklama', 'danisman']
        labels = {
            'proje_adi': 'Proje adı',
            'aciklama': 'Açıklama',
            'danisman': 'Danışman (isteğe bağlı)',
        }
        widgets = {'aciklama': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['danisman'].queryset = danisman_listesi()
        self.fields['danisman'].required = False
        self.fields['danisman'].empty_label = 'Daha sonra seçeceğim'


class DanismanSecForm(forms.ModelForm):
    """Grubun danışmanını seçme / değiştirme formu."""

    class Meta:
        model = ProjeGrubu
        fields = ['danisman']
        labels = {'danisman': 'Danışman'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['danisman'].queryset = danisman_listesi()
        self.fields['danisman'].required = True
        self.fields['danisman'].empty_label = 'Danışman seçin'


class UyeEkleForm(forms.Form):
    """Gruba ikinci öğrenciyi e-posta ile ekleme formu."""

    eposta = forms.EmailField(label='Eklenecek öğrencinin e-postası')

    def __init__(self, *args, grup=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.grup = grup
        self.ogrenci = None

    def clean_eposta(self):
        eposta = self.cleaned_data['eposta'].strip()
        ogrenci = Kullanici.objects.filter(eposta__iexact=eposta).first()
        if ogrenci is None:
            raise ValidationError('Bu e-posta ile kayıtlı kullanıcı yok.')
        if ogrenci.rol != 'ogrenci':
            raise ValidationError('Yalnızca öğrenciler gruba eklenebilir.')
        if GrupUyesi.objects.filter(ogrenci=ogrenci).exists():
            raise ValidationError('Bu öğrenci zaten bir grubun üyesi.')
        if self.grup.uyeler.count() >= 2:
            raise ValidationError('Bir grup en fazla 2 öğrenci içerebilir.')
        self.ogrenci = ogrenci
        return eposta