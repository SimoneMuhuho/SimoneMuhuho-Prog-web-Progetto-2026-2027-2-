import csv
from datetime import datetime
from django.core.management.base import BaseCommand
from gestione.models import SIMDisattiva, ContrattoTelefonico


class Command(BaseCommand):
    help = (
        'Importa le SIM disattivate da un CSV '
        '(colonne: codice, tipoSIM, eraAssociataA, dataAttivazione, dataDisattivazione)'
    )

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Percorso del file CSV')

    def handle(self, *args, **kwargs):
        csv_path = kwargs['csv_file']
        count = 0
        saltate = 0

        with open(csv_path, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                numero_contratto = (row.get('eraAssociataA') or '').strip()
                contratto = ContrattoTelefonico.objects.filter(numero=numero_contratto).first()
                if numero_contratto and not contratto:
                    # Il contratto potrebbe non esistere più: lo storico SIM lo consente (era_associata_a nullable)
                    self.stdout.write(self.style.WARNING(
                        f"Contratto {numero_contratto} non trovato per SIM {row.get('codice')}: campo lasciato vuoto."
                    ))

                try:
                    SIMDisattiva.objects.update_or_create(
                        codice=row['codice'],
                        defaults={
                            'tipo_sim': row['tipoSIM'],
                            'era_associata_a': contratto,
                            'data_attivazione': datetime.strptime(row['dataAttivazione'], '%Y-%m-%d').date(),
                            'data_disattivazione': datetime.strptime(row['dataDisattivazione'], '%Y-%m-%d').date(),
                        }
                    )
                    count += 1
                except Exception as e:
                    saltate += 1
                    self.stdout.write(self.style.ERROR(f"Riga saltata (codice {row.get('codice')}): {e}"))

        self.stdout.write(self.style.SUCCESS(f'Importate con successo {count} SIM disattivate ({saltate} saltate).'))
