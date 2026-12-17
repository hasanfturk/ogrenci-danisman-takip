from django.urls import path

from . import views, views_degerlendirme, views_gorev, views_gorusme, views_iptal, views_teslim

urlpatterns = [
    path('', views.ana_sayfa, name='ana_sayfa'),
    path('giris/', views.giris, name='giris'),
    path('cikis/', views.cikis, name='cikis'),
    path('ogrenci/', views.ogrenci_ana, name='ogrenci_ana'),
    path('danisman/', views.danisman_ana, name='danisman_ana'),
    path('grup/', views.grup_yonet, name='grup_yonet'),
    path('grup/olustur/', views.grup_olustur, name='grup_olustur'),

    # Görüşme planlama (SVT-1, SVT-2)
    path('danisman/slotlar/', views_gorusme.slotlar, name='slotlar'),
    path('danisman/slotlar/<int:slot_id>/iptal/', views_gorusme.slot_iptal, name='slot_iptal'),
    path('danisman/talepler/<int:talep_id>/onayla/', views_gorusme.talep_onayla, name='talep_onayla'),
    path('danisman/talepler/<int:talep_id>/reddet/', views_gorusme.talep_reddet, name='talep_reddet'),
    path('gorusme/talep/', views_gorusme.gorusme_talep, name='gorusme_talep'),

    # Görüşme talebi iptali (SVT-7)
    path('gorusme/talep/<int:talep_id>/iptal/', views_iptal.talep_iptal, name='talep_iptal'),

    # Görev atama ve takip (SVT-10)
    path('danisman/gorevler/', views_gorev.gorevler, name='gorevler'),
    path('danisman/gorevler/yeni/', views_gorev.gorev_olustur, name='gorev_olustur'),

    # Teslim (SVT-11)
    path('gorev/<int:gorev_id>/', views_teslim.gorev_detay, name='gorev_detay'),
    path('teslim/<int:teslim_id>/indir/', views_teslim.teslim_indir, name='teslim_indir'),

    # Teslim değerlendirme (SVT-4)
    path('teslim/<int:teslim_id>/degerlendir/', views_degerlendirme.teslim_degerlendir, name='teslim_degerlendir'),
]