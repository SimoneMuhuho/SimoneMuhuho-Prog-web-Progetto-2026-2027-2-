import os
import csv
from datetime import datetime
from django.core.management.base import BaseCommand
from django.conf import settings
from gestione.models import SIMAttiva, ContrattoTelefonico


class Command(BaseCommand):
    help = 'Importa le SIM attive da un CSV (default: data/SIMAttiva.csv)'

    def add_arguments(self, parser):
        parser.add_argument(
            'csv_file', nargs='?', type=str, default=None,
            help='Percorso del file CSV (opzionale: se omesso usa data/SIMAttiva.csv)'
        )

    def handle(self, *args, **options):
        file_path = options['csv_file'] or os.path.join(settings.BASE_DIR, 'data', 'SIMAttiva.csv')

        if not os.path.exists(file_path):
            self.stderr.write(self.style.ERROR(f"File non trovato nel percorso: {file_path}"))
            return

        self.stdout.write(self.style.NOTICE("Inizio importazione delle SIM attive..."))

        creati = 0
        saltati = 0

        with open(file_path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                numero = (row.get('associataA') or '').strip()
                contratto = ContrattoTelefonico.objects.filter(numero=numero).first()

                if not contratto:
                    saltati += 1
                    self.stdout.write(self.style.WARNING(
                        f"Riga saltata: contratto {numero} non trovato (SIM {row.get('codice')})."
                    ))
                    continue

                # Rispetta il vincolo 1:1: se il contratto ha già una SIM attiva, salta la riga
                if hasattr(contratto, 'sim_attiva'):
                    saltati += 1
                    self.stdout.write(self.style.WARNING(
                        f"Riga saltata: il contratto {numero} ha già una SIM attiva (dato duplicato nel CSV?)."
                    ))
                    continue

                try:
                    SIMAttiva.objects.update_or_create(
                        codice=row['codice'],
                        defaults={
                            'tipo_sim': row['tipoSIM'],
                            'associata_a': contratto,
                            'data_attivazione': datetime.strptime(row['dataAttivazione'], '%Y-%m-%d').date(),
                        }
                    )
                    creati += 1
                except Exception as e:
                    saltati += 1
                    self.stdout.write(self.style.ERROR(f"Riga saltata (codice {row.get('codice')}): {e}"))

        self.stdout.write(self.style.SUCCESS(
            f"Importazione completata: {creati} SIM attive importate, {saltati} saltate."
        ))