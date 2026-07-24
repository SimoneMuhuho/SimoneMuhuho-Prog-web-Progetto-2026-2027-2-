from django.urls import path
from . import views

urlpatterns = [
    # CANGIATO IL NAME: da 'lista_contratti' a 'contratti'
    # Ora il tag {% url 'contratti' %} nel base.html funzionerà alla perfezione!
    path('', views.lista_contratti, name='contratti'),
    
    path('api/', views.api_contratti, name='api_api_contratti'), # o lascia api_contratti
    path('api/attiva/', views.attiva_sim, name='attiva_sim'),
]