from django.contrib import admin
from .models import ContrattoTelefonico, Telefonata, SIMAttiva, SIMDisattiva, SIMNonAttiva


@admin.register(ContrattoTelefonico)
class ContrattoTelefonicoAdmin(admin.ModelAdmin):
    list_display = ('numero', 'tipo', 'data_attivazione', 'minuti_residui', 'credito_residuo')
    list_filter = ('tipo',)
    search_fields = ('numero',)


@admin.register(Telefonata)
class TelefonataAdmin(admin.ModelAdmin):
    list_display = ('id', 'effettuata_da', 'data', 'ora', 'durata', 'costo')
    list_filter = ('data',)
    search_fields = ('effettuata_da__numero',)


@admin.register(SIMAttiva)
class SIMAttivaAdmin(admin.ModelAdmin):
    list_display = ('codice', 'tipo_sim', 'associata_a', 'data_attivazione')
    list_filter = ('tipo_sim',)
    search_fields = ('codice', 'associata_a__numero')


@admin.register(SIMDisattiva)
class SIMDisattivaAdmin(admin.ModelAdmin):
    list_display = ('codice', 'tipo_sim', 'era_associata_a', 'data_attivazione', 'data_disattivazione')
    list_filter = ('tipo_sim',)
    search_fields = ('codice',)


@admin.register(SIMNonAttiva)
class SIMNonAttivaAdmin(admin.ModelAdmin):
    list_display = ('codice', 'tipo_sim')
    list_filter = ('tipo_sim',)
    search_fields = ('codice',)
