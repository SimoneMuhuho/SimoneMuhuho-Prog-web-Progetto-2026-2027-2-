from django.urls import path
from . import views

urlpatterns = [
    path('', views.lista_contratti, name='contratti'),
    
    path('api/', views.api_contratti, name='api_api_contratti'), 
    path('api/attiva/', views.attiva_sim, name='attiva_sim'),
]