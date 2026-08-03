from django.urls import path
from . import views

urlpatterns = [
    # Pagine
    path('contratti/', views.lista_contratti, name='contratti'),
    path('sim-disattivate/', views.lista_sim_disattivate, name='sim_disattivate'),
    path('dashboard/', views.dashboard, name='dashboard'),

    # API - Contratti
    path('api/dashboard/', views.api_dashboard, name='api_dashboard'),
    path('api/contratti/', views.api_contratti, name='api_contratti'),
    path('api/contratti/attiva/', views.attiva_sim, name='attiva_sim'),
    path('api/contratti/disattiva/', views.disattiva_sim, name='disattiva_sim'),

    # API - SIM Disattivate
    path('api/sim-disattivate/', views.api_sim_disattive, name='api_sim_disattive'),


    # API - SIM Non Attive
    path('sim-non-attive/', views.lista_sim_non_attive, name='sim_non_attive'),
    path('api/sim-non-attive/', views.api_sim_non_attive, name='api_sim_non_attive'),

    # Pagina + API - Telefonate
    path('telefonate/', views.lista_telefonate, name='telefonate'),
    path('api/telefonate/', views.api_telefonate, name='api_telefonate'),

    # Pagina + API - SIM Attive
    path('sim-attive/', views.lista_sim_attive, name='sim_attive'),
    path('api/sim-attive/', views.api_sim_attive, name='api_sim_attive'),
]