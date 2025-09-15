from django.db import models

class Colaborador(models.Model):
    nome = models.CharField(max_length=255)
    pis = models.CharField(max_length=11, unique=True)

    def __str__(self):
        return self.nome

class Batida(models.Model):
    colaborador = models.ForeignKey(Colaborador, on_delete=models.CASCADE)
    pis = models.CharField(max_length=11)
    data_hora = models.DateTimeField()
    batida1 = models.TimeField(null=True, blank=True)
    batida2 = models.TimeField(null=True, blank=True)
    batida3 = models.TimeField(null=True, blank=True)
    batida4 = models.TimeField(null=True, blank=True)

    class Meta:
        unique_together = ('colaborador', 'data_hora')

    def __str__(self):
        return f"Batidas de {self.colaborador.nome} em {self.data_hora}"

