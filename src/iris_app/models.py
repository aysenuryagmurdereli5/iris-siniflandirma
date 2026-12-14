from django.db import models


class BotanicalLocation(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="İstasyon Adı")
    region = models.CharField(max_length=100, verbose_name="Bölge / Şehir")
    climate_type = models.CharField(max_length=50, default="Temperate", verbose_name="İklim Tipi")
    soil_ph = models.FloatField(default=6.5, verbose_name="Toprak pH Değeri")
    established_date = models.DateField(verbose_name="Kuruluş Tarihi")
    notes = models.TextField(blank=True, null=True, verbose_name="Gözlem Notları")

    class Meta:
        verbose_name = "Botanical Location"
        verbose_name_plural = "Botanical Locations"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.region})"


class IrisSample(models.Model):
    SPECIES_CHOICES = [
        ('Iris-setosa', 'Iris Setosa'),
        ('Iris-versicolor', 'Iris Versicolor'),
        ('Iris-virginica', 'Iris Virginica'),
    ]

    location = models.ForeignKey(
        BotanicalLocation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='samples',
        verbose_name="Gözlem İstasyonu"
    )
    sepal_length = models.FloatField(verbose_name="Sepal Length (cm)")
    sepal_width = models.FloatField(verbose_name="Sepal Width (cm)")
    petal_length = models.FloatField(verbose_name="Petal Length (cm)")
    petal_width = models.FloatField(verbose_name="Petal Width (cm)")
    species = models.CharField(
        max_length=30,
        choices=SPECIES_CHOICES,
        verbose_name="Species"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Eklenme Tarihi")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Güncellenme Tarihi")

    class Meta:
        verbose_name = "Iris Sample"
        verbose_name_plural = "Iris Samples"
        ordering = ['id']

    def __str__(self):
        return f"#{self.id} - {self.species} ({self.sepal_length}, {self.sepal_width}, {self.petal_length}, {self.petal_width})"