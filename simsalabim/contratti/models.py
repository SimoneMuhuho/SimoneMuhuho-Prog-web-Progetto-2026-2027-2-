from django.db import models
from django.core.validators import RegexValidator

# Validatore per forzare l'inserimento di sole cifre numeriche (es. da 8 a 15 cifre)
phone_regex = RegexValidator(
    regex=r'^\d{8,15}$',
    message="Il numero di telefono deve contenere solo cifre numeriche (da 8 a 15 cifre)."
)

class ContrattoTelefonico(models.Model):
    TIPO_CHOICES = [
        ('ricarica', 'Ricarica'),
        ('consumo', 'Consumo'),
    ]

    # Campo stringa ma con vincolo strict sulle sole cifre numeriche
    numero = models.CharField(
        max_length=15, 
        primary_key=True, 
        validators=[phone_regex],
        verbose_name="Numero di Telefono"
    )
    data_attivazione = models.DateField(verbose_name="Data Attivazione")
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES, verbose_name="Tipo Contratto")
    minuti_residui = models.IntegerField(null=True, blank=True, verbose_name="Minuti Residui")
    credito_residuo = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name="Credito Residuo (€)")

    class Meta:
        verbose_name = "Contratto Telefonico"
        verbose_name_plural = "Contratti Telefonici"
        ordering = ['-data_attivazione']

    def __str__(self):
        return f"{self.numero} ({self.tipo})"


class SIMAttiva(models.Model):
    codice = models.CharField(max_length=20, primary_key=True)
    tipo_sim = models.CharField(max_length=20)
    associata_a = models.ForeignKey(ContrattoTelefonico, on_delete=models.CASCADE, related_name='sim_attive')
    data_attivazione = models.DateField()

    def __str__(self):
        return f"SIM Attiva {self.codice} - {self.tipo_sim}"


class SIMNonAttiva(models.Model):
    codice = models.CharField(max_length=20, primary_key=True)
    tipo_sim = models.CharField(max_length=20)

    def __str__(self):
        return f"SIM Magazzino {self.codice} ({self.tipo_sim})"


class Telefonata(models.Model):
    id = models.AutoField(primary_key=True)
    effettuata_da = models.ForeignKey(ContrattoTelefonico, on_delete=models.CASCADE, related_name='telefonate')
    numero_chiamato = models.CharField(max_length=15, validators=[phone_regex])
    data_ora = models.DateTimeField()
    durata_secondi = models.IntegerField()

    def __str__(self):
        return f"Chiamata da {self.effettuata_da_id} a {self.numero_chiamato}"
# Create your models here.
