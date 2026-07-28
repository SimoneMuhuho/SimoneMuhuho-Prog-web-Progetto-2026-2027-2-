from django.db import models
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError

# ══════════════════════════════════════════════════════════════════════
# VALIDATORI COMUNI
# ══════════════════════════════════════════════════════════════════════

phone_regex = RegexValidator(
    regex=r'^\d{8,15}$',
    message="Il numero di telefono deve contenere solo cifre numeriche (da 8 a 15 cifre)."
)

codice_sim_regex = RegexValidator(
    regex=r'^\d{15,20}$',
    message="Il codice SIM deve contenere solo cifre numeriche (15-20 cifre)."
)

TIPO_SIM_CHOICES = [
    ('nano', 'Nano'),
    ('micro', 'Micro'),
    ('standard', 'Standard'),
    ('eSIM', 'eSIM'),
]


# ══════════════════════════════════════════════════════════════════════
# CONTRATTO TELEFONICO
# ══════════════════════════════════════════════════════════════════════

class ContrattoTelefonico(models.Model):
    TIPO_CHOICES = [
        ('ricarica', 'Ricarica'),
        ('consumo', 'Consumo'),
    ]

    numero = models.CharField(
        max_length=15,
        primary_key=True,
        validators=[phone_regex],
        verbose_name="Numero di Telefono"
    )
    data_attivazione = models.DateField(verbose_name="Data Attivazione")
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES, verbose_name="Tipo Contratto")
    minuti_residui = models.IntegerField(null=True, blank=True, verbose_name="Minuti Residui")
    credito_residuo = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True, verbose_name="Credito Residuo (€)"
    )

    class Meta:
        verbose_name = "Contratto Telefonico"
        verbose_name_plural = "Contratti Telefonici"
        ordering = ['-data_attivazione']

    def __str__(self):
        return f"{self.numero} ({self.tipo})"


# ══════════════════════════════════════════════════════════════════════
# VINCOLO "CODICI SIM DISGIUNTI"
#
# SIMAttiva / SIMDisattiva / SIMNonAttiva sono tabelle separate, quindi
# il database non può da solo impedire che uno stesso codice compaia in
# più di una tabella. Questa funzione va richiamata esplicitamente prima
# di ogni inserimento (import CSV, attivazione, disattivazione).
# ══════════════════════════════════════════════════════════════════════

def verifica_codice_sim_univoco(codice, escludi_tabella=None):
    tabelle = {
        'attiva': SIMAttiva,
        'disattiva': SIMDisattiva,
        'non_attiva': SIMNonAttiva,
    }
    for nome, Model in tabelle.items():
        if nome == escludi_tabella:
            continue
        if Model.objects.filter(codice=codice).exists():
            raise ValidationError(
                f"Il codice SIM {codice} è già presente nella tabella '{nome}'. "
                "Un codice SIM può comparire in una sola tabella alla volta."
            )


# ══════════════════════════════════════════════════════════════════════
# SIM ATTIVA
# ══════════════════════════════════════════════════════════════════════

class SIMAttiva(models.Model):
    codice = models.CharField(max_length=20, primary_key=True, validators=[codice_sim_regex])
    tipo_sim = models.CharField(max_length=20, choices=TIPO_SIM_CHOICES)

    # Vincolo 1:1 -> un contratto può avere UNA SOLA SIM attiva alla volta
    associata_a = models.OneToOneField(
        ContrattoTelefonico,
        on_delete=models.CASCADE,
        related_name='sim_attiva'
    )
    data_attivazione = models.DateField()

    class Meta:
        verbose_name = "SIM Attiva"
        verbose_name_plural = "SIM Attive"
        ordering = ['-data_attivazione']

    def clean(self):
        verifica_codice_sim_univoco(self.codice, escludi_tabella='attiva')

    def __str__(self):
        return f"SIM Attiva {self.codice} - {self.tipo_sim}"


# ══════════════════════════════════════════════════════════════════════
# SIM DISATTIVA (storico)
# ══════════════════════════════════════════════════════════════════════

class SIMDisattiva(models.Model):
    codice = models.CharField(max_length=20, primary_key=True, validators=[codice_sim_regex])
    tipo_sim = models.CharField(max_length=20, choices=TIPO_SIM_CHOICES)

    # Un contratto può avere PIÙ SIM disattivate nel tempo -> non è 1:1.
    # SET_NULL: se il contratto viene eliminato, lo storico della SIM resta comunque consultabile.
    era_associata_a = models.ForeignKey(
        ContrattoTelefonico,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sim_disattivate'
    )
    data_attivazione = models.DateField()
    data_disattivazione = models.DateField()

    class Meta:
        verbose_name = "SIM Disattivata"
        verbose_name_plural = "SIM Disattivate"
        ordering = ['-data_disattivazione']

    def clean(self):
        verifica_codice_sim_univoco(self.codice, escludi_tabella='disattiva')
        if self.data_disattivazione and self.data_attivazione and self.data_disattivazione < self.data_attivazione:
            raise ValidationError("La data di disattivazione non può precedere la data di attivazione.")

    def __str__(self):
        return f"SIM Disattivata {self.codice}"


# ══════════════════════════════════════════════════════════════════════
# SIM NON ATTIVA (magazzino)
# ══════════════════════════════════════════════════════════════════════

class SIMNonAttiva(models.Model):
    codice = models.CharField(max_length=20, primary_key=True, validators=[codice_sim_regex])
    tipo_sim = models.CharField(max_length=20, choices=TIPO_SIM_CHOICES)

    class Meta:
        verbose_name = "SIM Non Attiva"
        verbose_name_plural = "SIM Non Attive (Magazzino)"

    def clean(self):
        verifica_codice_sim_univoco(self.codice, escludi_tabella='non_attiva')

    def __str__(self):
        return f"SIM Magazzino {self.codice} ({self.tipo_sim})"


# ══════════════════════════════════════════════════════════════════════
# TELEFONATA
# ══════════════════════════════════════════════════════════════════════

class Telefonata(models.Model):
    id = models.AutoField(primary_key=True)
    effettuata_da = models.ForeignKey(
        ContrattoTelefonico, on_delete=models.CASCADE, related_name='telefonate'
    )
    data = models.DateField()
    ora = models.TimeField()
    durata = models.IntegerField(verbose_name="Durata (secondi)")

    # Popolato SOLO per contratti 'ricarica' (scalano credito).
    # Resta null per contratti 'consumo' (scalano minuti_residui).
    costo = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)

    class Meta:
        verbose_name = "Telefonata"
        verbose_name_plural = "Telefonate"
        ordering = ['-data', '-ora']

    def __str__(self):
        return f"Chiamata da {self.effettuata_da_id} il {self.data} {self.ora}"
