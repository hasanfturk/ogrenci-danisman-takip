from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('takip.urls')),
]

# Yüklenen dosyalar /media/ adresinden doğrudan sunulmaz.
# Dosyalar yalnızca yetki kontrolü yapan teslim/<id>/indir/ adresinden indirilebilir (SVT-5, SVT-11).