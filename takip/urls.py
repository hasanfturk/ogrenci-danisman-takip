from django.urls import path

from . import views

urlpatterns = [
    path('', views.ana_sayfa, name='ana_sayfa'),
    path('giris/', views.giris, name='giris'),
    path('cikis/', views.cikis, name='cikis'),
    path('ogrenci/', views.ogrenci_ana, name='ogrenci_ana'),
    path('danisman/', views.danisman_ana, name='danisman_ana'),
    path('grup/', views.grup_yonet, name='grup_yonet'),
    path('grup/olustur/', views.grup_olustur, name='grup_olustur'),
]