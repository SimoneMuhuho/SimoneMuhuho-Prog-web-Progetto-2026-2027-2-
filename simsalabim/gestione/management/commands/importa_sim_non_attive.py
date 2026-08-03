import os
import csv
from django.core.management.base import BaseCommand
from django.conf import settings
from gestione.models import SIMNonAttiva

class Command(BaseCommand):
    help = 'Importa le SIM non attive da un CSV (default: data/simnonattiva.csv)'

    def add_arguments(self, parser):
        parser.add_argument(
            'csv_file', nargs='?', type=str, default=None,
            help='Percorso del file CSV (opzionale: se omesso usa data/simnonattiva.csv)'
        )

    def handle(self, *args, **options):
        # Utilizziamo settings.BASE_DIR per raggiungere in sicurezza la cartella data alla root
        file_path = options['csv_file'] or os.path.join(settings.BASE_DIR, 'data', 'simnonattiva.csv')

        if not os.path.exists(file_path):
            self.stderr.write(self.style.ERROR(f"File non trovato nel percorso: {file_path}"))
            return

        self.stdout.write(self.style.NOTICE("Inizio importazione delle SIM..."))

        contatore_creati = 0
        contatore_esistenti = 0

        try:
            with open(file_path, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    # Estraiamo i dati basandoci sulle chiavi usate nel vecchio PHP (codice e tipoSIM)
                    codice_sim = row.get('codice')
                    tipo_sim = row.get('tipoSIM')

                    if not codice_sim or not tipo_sim:
                        continue

                    # get_or_create evita errori di duplicazione se lanci il comando più volte
                    obj, created = SIMNonAttiva.objects.get_or_create(
                        codice=codice_sim,
                        defaults={'tipo_sim': tipo_sim}
                    )

                    if created:
                        contatore_creati += 1
                    else:
                        contatore_esistenti += 1

            self.stdout.write(self.style.SUCCESS(
                f"Importazione completata con successo!\n"
                f"- SIM aggiunte: {contatore_creati}\n"
                f"- SIM già presenti: {contatore_esistenti}"
            ))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Errore durante la lettura del CSV: {str(e)}"))