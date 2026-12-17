from django.conf import settings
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


class PredictionHistory(models.Model):
    """
    Kullanıcının yaptığı her tahmini saklar (Kişi 5).

    İlişkiler:
      - user   -> User        : tahmini kim yaptı (bir kullanıcının çok tahmini olur)
      - sample -> IrisSample  : tahmin hazır bir kayıt üzerinden yapıldıysa o kayıt (boş olabilir)
    Üç algoritmanın (KNN, Decision Tree, Random Forest) tahmini ve güven oranı ayrı ayrı tutulur.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="predictions", verbose_name="Kullanıcı",
    )
    sample = models.ForeignKey(
        IrisSample, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="predictions", verbose_name="İlgili Kayıt",
    )
    # Tahmin için girilen ölçümler
    sepal_length = models.FloatField(verbose_name="Sepal Length (cm)")
    sepal_width = models.FloatField(verbose_name="Sepal Width (cm)")
    petal_length = models.FloatField(verbose_name="Petal Length (cm)")
    petal_width = models.FloatField(verbose_name="Petal Width (cm)")
    # Her algoritmanın tahmini ve güveni (0-1 arası)
    knn_species = models.CharField(max_length=30, verbose_name="KNN Tahmini")
    knn_confidence = models.FloatField(verbose_name="KNN Güveni")
    decision_tree_species = models.CharField(max_length=30, verbose_name="Decision Tree Tahmini")
    decision_tree_confidence = models.FloatField(verbose_name="Decision Tree Güveni")
    random_forest_species = models.CharField(max_length=30, verbose_name="Random Forest Tahmini")
    random_forest_confidence = models.FloatField(verbose_name="Random Forest Güveni")
    consensus = models.CharField(max_length=30, verbose_name="Ortak Karar")
    # Kullanıcının tahmin sayfasında/API'de seçtiği algoritma (knn / decision_tree / random_forest)
    selected_algorithm = models.CharField(max_length=20, blank=True, default="", verbose_name="Seçilen Algoritma")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Tahmin Zamanı")

    class Meta:
        verbose_name = "Prediction History"
        verbose_name_plural = "Prediction Histories"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.user} -> {self.consensus} ({self.created_at:%d.%m.%Y %H:%M})"

    @classmethod
    def record(cls, user, values, result, sample=None, algorithm=""):
        """ml.predict() sonucunu veritabanına kaydeder. values: 4 ölçümlik sözlük."""
        p = result["predictions"]
        return cls.objects.create(
            user=user, sample=sample, **values,
            knn_species=p["knn"]["species"], knn_confidence=p["knn"]["confidence"],
            decision_tree_species=p["decision_tree"]["species"],
            decision_tree_confidence=p["decision_tree"]["confidence"],
            random_forest_species=p["random_forest"]["species"],
            random_forest_confidence=p["random_forest"]["confidence"],
            consensus=result["consensus"], selected_algorithm=algorithm,
        )
