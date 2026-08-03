import os
import csv
from datetime import datetime
from django.core.management.base import BaseCommand
from django.conf import settings
from gestione.models import Telefonata, ContrattoTelefonico


class Command(BaseCommand):
    help = 'Importa le telefonate da un CSV (default: data/Telefonata.csv)'

    def add_arguments(self, parser):
        parser.add_argument(
            'csv_file', nargs='?', type=str, default=None,
            help='Percorso del file CSV (opzionale: se omesso usa data/Telefonata.csv)'
        )

    def handle(self, *args, **options):
        file_path = options['csv_file'] or os.path.join(settings.BASE_DIR, 'data', 'Telefonata.csv')

        if not os.path.exists(file_path):
            self.stderr.write(self.style.ERROR(f"File non trovato nel percorso: {file_path}"))
            return

        self.stdout.write(self.style.NOTICE("Inizio importazione delle telefonate..."))

        creati = 0
        saltati = 0

        with open(file_path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                numero = (row.get('effettuataDa') or '').strip()
                contratto = ContrattoTelefonico.objects.filter(numero=numero).first()

                if not contratto:
                    saltati += 1
                    self.stdout.write(self.style.WARNING(
                        f"Riga saltata: contratto {numero} non trovato (telefonata id {row.get('id')})."
                    ))
                    continue

                costo_str = (row.get('costo') or '').strip()
                costo = float(costo_str) if costo_str else None

                Telefonata.objects.update_or_create(
                    id=int(row['id']),
                    defaults={
                        'effettuata_da': contratto,
                        'data': datetime.strptime(row['data'], '%Y-%m-%d').date(),
                        'ora': datetime.strptime(row['ora'], '%H:%M:%S').time(),
                        'durata': int(row['durata']),
                        'costo': costo,
                    }
                )
                creati += 1

        self.stdout.write(self.style.SUCCESS(
            f"Importazione completata: {creati} telefonate importate, {saltati} saltate."
        ))