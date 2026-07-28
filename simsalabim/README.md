# SIM Salabim - Django

## Avvio rapido (nessun server esterno richiesto)

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py importa_contratti data/contrattotelefonico.csv
python manage.py importa_sim_disattive data/simdisattiva.csv   # opzionale, se hai il CSV

python manage.py createsuperuser   # opzionale, per l'admin
python manage.py runserver
```

Poi apri http://127.0.0.1:8000/

## Cosa è stato corretto rispetto alla versione caricata

- Aggiunto il modello `SIMDisattiva` (mancava completamente).
- `SIMAttiva.associata_a` ora è `OneToOneField` (vincolo 1:1 SIM-contratto).
- Aggiunto il campo `costo` a `Telefonata` (necessario per la logica ricarica/consumo).
- `Telefonata` ora ha `data` e `ora` separati (come nello schema PHP originale), rimosso il campo `numero_chiamato` non previsto dallo schema.
- `attiva_sim` ora controlla esplicitamente se il contratto ha già una SIM attiva prima di procedere.
- Aggiunta `disattiva_sim` (mancava del tutto la possibilità di disattivare una SIM).
- Aggiunta la validazione "codici SIM disgiunti" tra le tre tabelle SIM (`verifica_codice_sim_univoco` in `models.py`).
- Registrati tutti e 5 i modelli in `admin.py`.
- App rinominata da `contratti` a `gestione` (ora contiene l'intero dominio, non solo i contratti).
- Nuova pagina **SIM Disattivate** (`/sim-disattivate/`), completa di API, filtri e modale di dettaglio.
- Il bottone "Attiva" nella tabella contratti è ora disabilitato se il contratto ha già una SIM attiva.

## Nota

La parte di styling Bootstrap/CSS non è stata toccata (in carico a un collega).
