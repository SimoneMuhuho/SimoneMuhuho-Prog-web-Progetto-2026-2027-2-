from decimal import Decimal, InvalidOperation

from django.shortcuts import render
from django.http import JsonResponse
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import (
    ContrattoTelefonico, Telefonata, SIMAttiva, SIMDisattiva, SIMNonAttiva,
)

# PAGINA: Dashboard

def dashboard(request):
    """Renderizza la pagina Dashboard con tutti i dati pre-calcolati."""
    # Conteggi generali dei pannelli
    totale_contratti = ContrattoTelefonico.objects.count()
    sim_attive = SIMAttiva.objects.count()
    sim_non_attive = SIMNonAttiva.objects.count()
    sim_disattive = SIMDisattiva.objects.count()

    # Dati numerici Ricarica vs Consumo
    num_ricarica = ContrattoTelefonico.objects.filter(tipo='ricarica').count()
    num_consumo = ContrattoTelefonico.objects.filter(tipo='consumo').count()

    # Calcolo percentuali
    if totale_contratti > 0:
        perc_ricarica = round((num_ricarica / totale_contratti) * 100)
        perc_consumo = round((num_consumo / totale_contratti) * 100)
    else:
        perc_ricarica = 0
        perc_consumo = 0

    stats_dashboard = {
        'totale_contratti': totale_contratti,
        'sim_attive': sim_attive,
        'sim_non_attive': sim_non_attive,
        'sim_disattive': sim_disattive,
        'num_ricarica': num_ricarica,
        'num_consumo': num_consumo,
        'perc_ricarica': perc_ricarica,
        'perc_consumo': perc_consumo,
    }

    # Ultime 5 chiamate effettuate
    ultime_chiamate = Telefonata.objects.select_related('effettuata_da').order_by('-data', '-ora')[:5]

    context = {
        'stats_dashboard': stats_dashboard,
        'ultime_chiamate': ultime_chiamate,
    }

    return render(request, 'gestione/dashboard.html', context)


def api_dashboard(request):
    """Endpoint API per recuperare i dati della Dashboard via JSON."""
    totale_contratti = ContrattoTelefonico.objects.count()
    num_ricarica = ContrattoTelefonico.objects.filter(tipo='ricarica').count()
    num_consumo = ContrattoTelefonico.objects.filter(tipo='consumo').count()

    if totale_contratti > 0:
        perc_ricarica = round((num_ricarica / totale_contratti) * 100)
        perc_consumo = round((num_consumo / totale_contratti) * 100)
    else:
        perc_ricarica = 0
        perc_consumo = 0

    stats = {
        'totale_contratti': totale_contratti,
        'sim_attive': SIMAttiva.objects.count(),
        'sim_non_attive': SIMNonAttiva.objects.count(),
        'sim_disattive': SIMDisattiva.objects.count(),
        'num_ricarica': num_ricarica,
        'num_consumo': num_consumo,
        'perc_ricarica': perc_ricarica,
        'perc_consumo': perc_consumo,
    }

    ultime_chiamate_qs = Telefonata.objects.select_related('effettuata_da').order_by('-data', '-ora')[:5]
    ultime_chiamate = []
    for t in ultime_chiamate_qs:
        ultime_chiamate.append({
            'effettuataDa': t.effettuata_da_id,
            'durata': t.durata,
            'costo': float(t.costo) if t.costo is not None else 0.0,
            'data': t.data.strftime('%Y-%m-%d'),
            'ora': t.ora.strftime('%H:%M:%S'),
        })

    return JsonResponse({
        'success': True,
        'stats': stats,
        'ultime_chiamate': ultime_chiamate
    })


# PAGINA: Contratti Telefonici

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


# PAGINA: SIM Disattivate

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


# PAGINA: SIM Non Attive (Magazzino)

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


# PAGINA: Telefonate

def lista_telefonate(request):
    return render(request, 'gestione/telefonate.html')


def api_telefonate(request):
    action = request.GET.get('action') or request.POST.get('action', 'list')

    if action == 'list':
        telefonate = Telefonata.objects.select_related('effettuata_da').all()
        data = []
        for t in telefonate:
            data.append({
                'id': t.id,
                'effettuataDa': t.effettuata_da_id,
                'tipoContratto': t.effettuata_da.tipo if t.effettuata_da_id else None,
                'data': t.data.strftime('%Y-%m-%d'),
                'ora': t.ora.strftime('%H:%M:%S'),
                'durata': t.durata,
                'costo': float(t.costo) if t.costo is not None else None,
            })
        return JsonResponse({'success': True, 'data': data})

    if action == 'get_tipo_contratto':
        numero = request.GET.get('numero', '').strip()
        if not numero:
            return JsonResponse({'success': False, 'message': 'Numero non fornito.'})
        try:
            contratto = ContrattoTelefonico.objects.get(numero=numero)
            return JsonResponse({'success': True, 'tipo': contratto.tipo})
        except ContrattoTelefonico.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Contratto non trovato.'})

    if action == 'create':
        return _crea_telefonata(request)

    if action == 'update':
        return _aggiorna_telefonata(request)

    if action == 'delete':
        return _elimina_telefonata(request)

    return JsonResponse({'success': False, 'message': 'Azione non valida'}, status=400)


def _crea_telefonata(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Metodo non consentito. Usa POST.'}, status=405)

    numero = (request.POST.get('effettuataDa') or '').strip()
    data_str = request.POST.get('data')
    ora_str = request.POST.get('ora')
    durata_str = request.POST.get('durata')
    costo_str = request.POST.get('costo')

    if not numero or not data_str or not ora_str or not durata_str:
        return JsonResponse({'success': False, 'message': 'Tutti i campi obbligatori devono essere compilati.'}, status=400)

    try:
        durata = int(durata_str)
        if durata <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return JsonResponse({'success': False, 'message': 'La durata deve essere maggiore di 0.'}, status=400)

    try:
        with transaction.atomic():
            # Come nel PHP originale: la SIM deve essere attiva per poter effettuare una chiamata
            if not SIMAttiva.objects.filter(associata_a_id=numero).exists():
                return JsonResponse({'success': False, 'message': 'Il numero inserito non ha SIM associate.'}, status=400)

            try:
                contratto = ContrattoTelefonico.objects.select_for_update().get(numero=numero)
            except ContrattoTelefonico.DoesNotExist:
                return JsonResponse(
                    {'success': False, 'message': 'Il numero SIM inserito non corrisponde a un contratto valido.'},
                    status=404
                )

            if contratto.tipo == 'consumo':
                minuti_telefonata = -(-durata // 60)  # ceil(durata / 60)
                if (contratto.minuti_residui or 0) < minuti_telefonata:
                    return JsonResponse(
                        {'success': False, 'message': 'Minuti insufficienti sul contratto a consumo per coprire la telefonata.'},
                        status=409
                    )
                contratto.minuti_residui = (contratto.minuti_residui or 0) - minuti_telefonata
                contratto.save(update_fields=['minuti_residui'])
                costo_salvabile = None
            else:
                if costo_str in (None, ''):
                    return JsonResponse({'success': False, 'message': 'Il costo è obbligatorio per i contratti ricarica.'}, status=400)
                try:
                    costo_salvabile = Decimal(costo_str)
                except InvalidOperation:
                    return JsonResponse({'success': False, 'message': 'Costo non valido.'}, status=400)

                if (contratto.credito_residuo or Decimal('0')) < costo_salvabile:
                    return JsonResponse(
                        {'success': False, 'message': 'Credito residuo insufficiente sul contratto ricarica per coprire il costo della chiamata.'},
                        status=409
                    )
                contratto.credito_residuo = (contratto.credito_residuo or Decimal('0')) - costo_salvabile
                contratto.save(update_fields=['credito_residuo'])

            nuova = Telefonata.objects.create(
                effettuata_da=contratto,
                data=data_str,
                ora=ora_str,
                durata=durata,
                costo=costo_salvabile,
            )

            return JsonResponse({'success': True, 'id': nuova.id, 'tipoContratto': contratto.tipo})

    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Errore scrittura: {str(e)}'}, status=500)


def _aggiorna_telefonata(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Metodo non consentito. Usa POST.'}, status=405)

    id_ = request.POST.get('id')
    durata_str = request.POST.get('durata')
    costo_str = request.POST.get('costo')

    if not id_ or durata_str is None:
        return JsonResponse({'success': False, 'message': 'Parametri mancanti per la modifica.'}, status=400)

    try:
        t = Telefonata.objects.select_related('effettuata_da').get(pk=id_)
    except Telefonata.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Telefonata non trovata.'}, status=404)

    if not t.effettuata_da_id:
        return JsonResponse(
            {'success': False, 'message': 'Impossibile determinare il tipo di contratto per questa telefonata.'},
            status=409
        )
    tipo_contratto = t.effettuata_da.tipo

    try:
        durata = int(durata_str)
        if durata <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return JsonResponse({'success': False, 'message': 'Inserire un numero di minuti/secondi valido.'}, status=400)

    if tipo_contratto == 'consumo':
        costo_salvabile = None
    else:
        if costo_str in (None, ''):
            return JsonResponse({'success': False, 'message': 'Il costo è obbligatorio per i contratti ricarica.'}, status=400)
        try:
            costo_salvabile = Decimal(costo_str)
        except InvalidOperation:
            return JsonResponse({'success': False, 'message': 'Costo non valido.'}, status=400)

    # Nota: come nel progetto originale, la modifica NON ricalcola i residui del
    # contratto (minuti/credito) — quelli vengono aggiornati solo in creazione/eliminazione.
    t.durata = durata
    t.costo = costo_salvabile
    t.save(update_fields=['durata', 'costo'])

    return JsonResponse({'success': True, 'message': 'Modifica effettuata con successo.'})


def _elimina_telefonata(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Metodo non consentito. Usa POST.'}, status=405)

    id_ = request.POST.get('id')
    if not id_:
        return JsonResponse({'success': False, 'message': 'ID mancante.'}, status=400)

    try:
        with transaction.atomic():
            try:
                t = Telefonata.objects.select_related('effettuata_da').select_for_update().get(pk=id_)
            except Telefonata.DoesNotExist:
                return JsonResponse({'success': False, 'message': 'Telefonata non trovata o già eliminata.'}, status=404)

            # Storno: se il contratto esiste ancora, restituiamo minuti o credito consumati
            if t.effettuata_da_id:
                contratto = ContrattoTelefonico.objects.select_for_update().get(pk=t.effettuata_da_id)
                if contratto.tipo == 'consumo':
                    minuti_da_stornare = -(-t.durata // 60)
                    contratto.minuti_residui = (contratto.minuti_residui or 0) + minuti_da_stornare
                    contratto.save(update_fields=['minuti_residui'])
                else:
                    credito_da_stornare = t.costo or Decimal('0')
                    if credito_da_stornare > 0:
                        contratto.credito_residuo = (contratto.credito_residuo or Decimal('0')) + credito_da_stornare
                        contratto.save(update_fields=['credito_residuo'])

            t.delete()
            return JsonResponse({'success': True, 'message': 'Telefonata eliminata e contatori ripristinati correttamente.'})

    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Errore eliminazione e storno: {str(e)}'}, status=500)


# PAGINA: SIM Attive

def lista_sim_attive(request):
    return render(request, 'gestione/sim_attive.html')


def api_sim_attive(request):
    action = request.GET.get('action', 'list')

    if action == 'list':
        sims = SIMAttiva.objects.select_related('associata_a').all()
        data = [_serializza_sim_attiva(s) for s in sims]
        return JsonResponse({'success': True, 'data': data})

    if action == 'get':
        codice = request.GET.get('codice', '').strip()
        if not codice:
            return JsonResponse({'success': False, 'message': 'Codice mancante'})
        try:
            s = SIMAttiva.objects.select_related('associata_a').get(codice=codice)
        except SIMAttiva.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'SIM non trovata'})
        return JsonResponse({'success': True, 'data': _serializza_sim_attiva(s)})

    return JsonResponse({'success': False, 'message': 'Azione non valida'}, status=400)


def _serializza_sim_attiva(s):
    return {
        'codice': s.codice,
        'tipoSIM': s.tipo_sim,
        'numero': s.associata_a_id,
        'dataAttivazione': s.data_attivazione.strftime('%Y-%m-%d'),
    }