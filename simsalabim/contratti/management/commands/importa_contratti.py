import csv
from datetime import datetime
from django.core.management.base import BaseCommand
from contratti.models import ContrattoTelefonico

class Command(BaseCommand):
    help = 'Importa i contratti telefonici dal file contrattotelefonico.csv'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Percorso del file CSV')

    def handle(self, *args, **kwargs):
        csv_path = kwargs['csv_file']
        count = 0
        
        with open(csv_path, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                minuti = int(row['minutiResidui']) if row.get('minutiResidui') else None
                
                # Gestione pulizia del credito (rimuove eventuali caratteri extra)
                credito_str = row.get('creditoResiduo', '').strip()
                credito = float(credito_str) if credito_str and credito_str != '.' else None

                ContrattoTelefonico.objects.update_or_create(
                    numero=row['numero'],
                    defaults={
                        'data_attivazione': datetime.strptime(row['dataAttivazione'], '%Y-%m-%d').date(),
                        'tipo': row['tipo'],
                        'minuti_residui': minuti,
                        'credito_residuo': credito,
                    }
                )
                count += 1

        self.stdout.write(self.style.SUCCESS(f'Importati con successo {count} contratti.'))