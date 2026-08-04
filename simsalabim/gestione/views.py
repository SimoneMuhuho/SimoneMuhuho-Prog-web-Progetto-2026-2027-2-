from django.shortcuts import render
from django.http import JsonResponse
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import (
    ContrattoTelefonico, Telefonata, SIMAttiva, SIMDisattiva, SIMNonAttiva,
)

<<<<<<< HEAD
<<<<<<< Updated upstream
<<<<<<< Updated upstream
=======
=======
>>>>>>> Stashed changes

# ══════════════════════════════════════════════════════════════════════
# PAGINA: Dashboard
# ══════════════════════════════════════════════════════════════════════

def dashboard(request):
    totale_contratti = ContrattoTelefonico.objects.count()
    num_ricarica = ContrattoTelefonico.objects.filter(tipo='ricarica').count()
    num_consumo = ContrattoTelefonico.objects.filter(tipo='consumo').count()

    if totale_contratti > 0:
        perc_ricarica = round(num_ricarica / totale_contratti * 100)
        # perc_consumo = 100 - perc_ricarica, cosi' la barra fa sempre esattamente 100%
        # invece di sommare due arrotondamenti indipendenti (che a volte danno 99% o 101%)
        perc_consumo = 100 - perc_ricarica
    else:
        perc_ricarica = 0
        perc_consumo = 0

    stats_dashboard = {
        'totale_contratti': totale_contratti,
        'num_ricarica': num_ricarica,
        'num_consumo': num_consumo,
        'perc_ricarica': perc_ricarica,
        'perc_consumo': perc_consumo,
        'sim_attive': SIMAttiva.objects.count(),
        'sim_non_attive': SIMNonAttiva.objects.count(),
        'sim_disattive': SIMDisattiva.objects.count(),
    }

    ultime_chiamate = Telefonata.objects.select_related('effettuata_da').order_by('-data', '-ora')[:10]

    return render(request, 'gestione/dashboard.html', {
        'stats_dashboard': stats_dashboard,
        'ultime_chiamate': ultime_chiamate,
    })

>>>>>>> Stashed changes
=======
>>>>>>> parent of 2de7fa4 (Aggiunta della pagina Dashboard e sistemazione modifiche)

# ══════════════════════════════════════════════════════════════════════
# PAGINA: Contratti Telefonici
# ══════════════════════════════════════════════════════════════════════

def lista_contratti(request):
    return render(request, 'gestione/contratti.html')


def api_contratti(request):
    action = request.GET.get('action') or request.POST.get('action')

    if action == 'list':
        contratti = ContrattoTelefonico.objects.all()
        data = []
        for c in contratti:
            sim_attiva = getattr(c, 'sim_attiva', None)
            data.append({
                'numero': c.numero,
                'dataAttivazione': c.data_attivazione.strftime('%Y-%m-%d') if c.data_attivazione else None,
                'tipo': c.tipo,
                'minutiResidui': c.minuti_residui,
                'creditoResiduo': float(c.credito_residuo) if c.credito_residuo is not None else 0.0,
                'numTelefonate': c.telefonate.count(),
                'simAttiva': sim_attiva.codice if sim_attiva else None,
                'numDisattive': c.sim_disattivate.count(),
            })
        return JsonResponse({'success': True, 'data': data})

    return JsonResponse({'success': False, 'message': 'Azione non valida'}, status=400)


def attiva_sim(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Metodo non consentito. Usa POST.'}, status=405)

    numero_contratto = request.POST.get('numeroContratto')
    codice_sim = request.POST.get('codiceSIM')
    tipo_sim = request.POST.get('tipoSIM')

    if not numero_contratto:
        return JsonResponse({'success': False, 'message': 'Numero contratto mancante.'}, status=400)

    try:
        with transaction.atomic():
            contratto = ContrattoTelefonico.objects.select_for_update().get(numero=numero_contratto)

            if SIMAttiva.objects.filter(associata_a=contratto).exists():
                return JsonResponse(
                    {'success': False, 'message': 'Il contratto ha già una SIM attiva associata.'},
                    status=409
                )

            if codice_sim:
                sim_magazzino = SIMNonAttiva.objects.select_for_update().get(codice=codice_sim)
            elif tipo_sim:
                sim_magazzino = SIMNonAttiva.objects.select_for_update().filter(tipo_sim=tipo_sim).first()
                if not sim_magazzino:
                    return JsonResponse(
                        {'success': False, 'message': f'Nessuna SIM di tipo {tipo_sim} in magazzino.'},
                        status=404
                    )
            else:
                return JsonResponse({'success': False, 'message': 'Specifica codice o tipo SIM.'}, status=400)

            codice_sim = sim_magazzino.codice
            tipo_sim_sim = sim_magazzino.tipo_sim
            sim_magazzino.delete()

            nuova_sim_attiva = SIMAttiva(
                codice=codice_sim,
                tipo_sim=tipo_sim_sim,
                associata_a=contratto,
                data_attivazione=timezone.now().date()
            )
            nuova_sim_attiva.full_clean()
            nuova_sim_attiva.save()

            return JsonResponse({
                'success': True,
                'codice': nuova_sim_attiva.codice,
                'tipoSIM': nuova_sim_attiva.tipo_sim,
                'message': f'SIM {nuova_sim_attiva.codice} attivata sul contratto {contratto.numero}.'
            })

    except ContrattoTelefonico.DoesNotExist:
        return JsonResponse({'success': False, 'message': f'Contratto {numero_contratto} non trovato.'}, status=404)
    except SIMNonAttiva.DoesNotExist:
        return JsonResponse({'success': False, 'message': f'SIM {codice_sim} non trovata in magazzino.'}, status=404)
    except ValidationError as e:
        return JsonResponse({'success': False, 'message': '; '.join(e.messages)}, status=409)
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Errore di sistema: {str(e)}'}, status=500)


def disattiva_sim(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Metodo non consentito. Usa POST.'}, status=405)

    codice = request.POST.get('codice')
    data_disattivazione = request.POST.get('dataDisattivazione')

    if not codice or not data_disattivazione:
        return JsonResponse({'success': False, 'message': 'Dati mancanti.'}, status=400)

    try:
        with transaction.atomic():
            sim = SIMAttiva.objects.select_for_update().get(codice=codice)

            codice_sim = sim.codice
            tipo_sim_sim = sim.tipo_sim
            contratto_sim = sim.associata_a
            data_att_sim = sim.data_attivazione
            sim.delete()

            nuova_disattiva = SIMDisattiva(
                codice=codice_sim,
                tipo_sim=tipo_sim_sim,
                era_associata_a=contratto_sim,
                data_attivazione=data_att_sim,
                data_disattivazione=data_disattivazione,
            )
            nuova_disattiva.full_clean()
            nuova_disattiva.save()

            return JsonResponse({'success': True, 'message': f'SIM {codice} disattivata con successo.'})

    except SIMAttiva.DoesNotExist:
        return JsonResponse({'success': False, 'message': f'SIM attiva {codice} non trovata.'}, status=404)
    except ValidationError as e:
        return JsonResponse({'success': False, 'message': '; '.join(e.messages)}, status=409)
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Errore di sistema: {str(e)}'}, status=500)


# ══════════════════════════════════════════════════════════════════════
# PAGINA: SIM Disattivate
# ══════════════════════════════════════════════════════════════════════

def lista_sim_disattivate(request):
    return render(request, 'gestione/sim_disattivate.html')


def api_sim_disattive(request):
    action = request.GET.get('action', 'list')

    if action == 'list':
        sims = SIMDisattiva.objects.select_related('era_associata_a').all()
        data = [_serializza_sim_disattiva(s) for s in sims]
        return JsonResponse({'success': True, 'data': data})

    if action == 'get':
        codice = request.GET.get('codice', '').strip()
        if not codice:
            return JsonResponse({'success': False, 'message': 'Codice mancante'})
        try:
            s = SIMDisattiva.objects.select_related('era_associata_a').get(codice=codice)
        except SIMDisattiva.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'SIM non trovata'})
        return JsonResponse({'success': True, 'data': _serializza_sim_disattiva(s)})

    if action == 'by_contratto':
        numero = request.GET.get('numero', '')
        if not numero:
            return JsonResponse({'success': False, 'message': 'Numero contratto mancante'})
        sims = SIMDisattiva.objects.filter(era_associata_a_id=numero).order_by('-data_disattivazione')
        data = [_serializza_sim_disattiva(s) for s in sims]
        return JsonResponse({'success': True, 'data': data})

    return JsonResponse({'success': False, 'message': 'Azione non valida'}, status=400)


def _serializza_sim_disattiva(s):
    return {
        'codice': s.codice,
        'tipoSIM': s.tipo_sim,
        'eraAssociataA': s.era_associata_a_id,
        'dataAttivazione': s.data_attivazione.strftime('%Y-%m-%d'),
        'dataDisattivazione': s.data_disattivazione.strftime('%Y-%m-%d'),
    }


# ══════════════════════════════════════════════════════════════════════
# PAGINA: SIM Non Attive (Magazzino)
# ══════════════════════════════════════════════════════════════════════

def lista_sim_non_attive(request):
    return render(request, 'gestione/sim_non_attive.html')


def api_sim_non_attive(request):
    action = request.GET.get('action') or request.POST.get('action', 'list')

    if action == 'list':
        sims = SIMNonAttiva.objects.all()
        data = [{'codice': s.codice, 'tipoSIM': s.tipo_sim} for s in sims]
        return JsonResponse({'success': True, 'data': data})

    elif action == 'get':
        # FIX: .strip() previene spazi vuoti o formattazioni anomale sui codici numerici lunghi
        codice = request.GET.get('codice', '').strip()
        if not codice:
            return JsonResponse({'success': False, 'message': 'Codice mancante'})
            
        try:
            s = SIMNonAttiva.objects.get(codice=codice)
            return JsonResponse({
                'success': True, 
                'data': {'codice': s.codice, 'tipoSIM': s.tipo_sim}
            })
        except SIMNonAttiva.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'SIM non trovata'})

    return JsonResponse({'success': False, 'message': 'Azione non valida'}, status=400)