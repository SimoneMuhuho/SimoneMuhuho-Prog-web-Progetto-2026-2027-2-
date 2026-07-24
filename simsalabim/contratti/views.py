from django.shortcuts import render
from django.http import JsonResponse
from django.db import transaction
from django.utils import timezone
import json

# Importiamo tutti i modelli corretti
from .models import ContrattoTelefonico, Telefonata, SIMAttiva, SIMNonAttiva

# ---------------------------------------------------------
# 1. VISTA HTML: Mostra l'interfaccia grafica
# ---------------------------------------------------------
def lista_contratti(request):
    return render(request, 'contratti/contratti.html')

# ---------------------------------------------------------
# 2. API LETTURA: Fornisce i dati alla tabella
# ---------------------------------------------------------
def api_contratti(request):
    action = request.GET.get('action') or request.POST.get('action')

    if action == 'list':
        contratti = ContrattoTelefonico.objects.all().order_by('-data_attivazione')
        
        data = []
        for c in contratti:
            num_tel = Telefonata.objects.filter(effettuata_da=c).count()
            sim_attiva = SIMAttiva.objects.filter(associata_a=c).first()
            
            data.append({
                'numero': c.numero,
                'dataAttivazione': c.data_attivazione.strftime('%Y-%m-%d') if c.data_attivazione else None,
                'tipo': c.tipo,
                'minutiResidui': c.minuti_residui,
                'creditoResiduo': float(c.credito_residuo) if c.credito_residuo is not None else 0.0,
                'numTelefonate': num_tel,
                'simAttiva': sim_attiva.codice if sim_attiva else None
            })
        return JsonResponse({'success': True, 'data': data})

    return JsonResponse({'success': False, 'message': 'Azione non valida'}, status=400)

# ---------------------------------------------------------
# 3. API SCRITTURA: Logica di attivazione della SIM
# ---------------------------------------------------------
def attiva_sim(request):
    if request.method == 'POST':
        numero_contratto = request.POST.get('numeroContratto')
        codice_sim = request.POST.get('codiceSIM') 
        tipo_sim = request.POST.get('tipoSIM')
        
        if not numero_contratto:
            return JsonResponse({'success': False, 'message': 'Numero contratto mancante.'}, status=400)
            
        try:
            with transaction.atomic():
                contratto = ContrattoTelefonico.objects.select_for_update().get(numero=numero_contratto)
                
                if codice_sim:
                    sim_magazzino = SIMNonAttiva.objects.select_for_update().get(codice=codice_sim)
                elif tipo_sim:
                    sim_magazzino = SIMNonAttiva.objects.select_for_update().filter(tipo_sim=tipo_sim).first()
                    if not sim_magazzino:
                        return JsonResponse({'success': False, 'message': f'Nessuna SIM di tipo {tipo_sim} in magazzino.'}, status=404)
                else:
                    return JsonResponse({'success': False, 'message': 'Specifica codice o tipo SIM.'}, status=400)

                nuova_sim_attiva = SIMAttiva(
                    codice=sim_magazzino.codice,
                    tipo_sim=sim_magazzino.tipo_sim,
                    associata_a=contratto,
                    data_attivazione=timezone.now().date()
                )
                nuova_sim_attiva.save()
                
                sim_magazzino.delete()
                
                return JsonResponse({
                    'success': True, 
                    'message': f'SIM {nuova_sim_attiva.codice} attivata sul contratto {contratto.numero}.'
                })
                
        except ContrattoTelefonico.DoesNotExist:
            return JsonResponse({'success': False, 'message': f'Contratto {numero_contratto} non trovato.'}, status=404)
        except SIMNonAttiva.DoesNotExist:
            return JsonResponse({'success': False, 'message': f'SIM {codice_sim} non trovata in magazzino.'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Errore di sistema: {str(e)}'}, status=500)

    return JsonResponse({'success': False, 'message': 'Metodo non consentito. Usa POST.'}, status=405)