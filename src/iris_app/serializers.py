"""REST API serializer'ları (Kişi 5).

Serializer = Python nesnesi <-> JSON dönüştürücüsü. Aynı zamanda gelen JSON'u doğrular
(web tarafındaki Form'ların API karşılığı).
"""
from rest_framework import serializers

from . import ml
from .models import IrisSample, PredictionHistory

# Ölçüm alanları için ortak kural: 0.1 ile 20 cm arası (web formuyla aynı)
MEASUREMENT_RULES = {"min_value": 0.1, "max_value": 20}


class IrisSampleSerializer(serializers.ModelSerializer):
    """Iris kaydı: API üzerinden Create / Read / Update / Delete için."""

    # Salt-okunur yardımcı alanlar: tür adı ve istasyon adı okunur halde gelir
    species_display = serializers.CharField(source="get_species_display", read_only=True)
    location_name = serializers.SerializerMethodField()

    class Meta:
        model = IrisSample
        fields = [
            "id", "location", "location_name", "sepal_length", "sepal_width",
            "petal_length", "petal_width", "species", "species_display",
            "created_at", "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]
        extra_kwargs = {
            "sepal_length": MEASUREMENT_RULES, "sepal_width": MEASUREMENT_RULES,
            "petal_length": MEASUREMENT_RULES, "petal_width": MEASUREMENT_RULES,
        }

    def get_location_name(self, obj):
        return obj.location.name if obj.location else None


class PredictionAlgorithmSerializer(serializers.Serializer):
    """Sadece algoritma seçimi (kayıtlı çiçek üzerinden tahminde ölçümler kayıttan gelir)."""
    algorithm = serializers.ChoiceField(choices=ml.ALGORITHM_CHOICES, default="random_forest")


class PredictionInputSerializer(PredictionAlgorithmSerializer):
    """Tahmin isteği: 4 ölçüm + isteğe bağlı algoritma seçimi (knn / decision_tree / random_forest)."""
    sepal_length = serializers.FloatField(**MEASUREMENT_RULES)
    sepal_width = serializers.FloatField(**MEASUREMENT_RULES)
    petal_length = serializers.FloatField(**MEASUREMENT_RULES)
    petal_width = serializers.FloatField(**MEASUREMENT_RULES)


class PredictionHistorySerializer(serializers.ModelSerializer):
    """Geçmiş tahminler (sadece okunur)."""
    user = serializers.StringRelatedField()

    class Meta:
        model = PredictionHistory
        fields = [
            "id", "user", "sample", "sepal_length", "sepal_width", "petal_length", "petal_width",
            "knn_species", "knn_confidence", "decision_tree_species", "decision_tree_confidence",
            "random_forest_species", "random_forest_confidence", "consensus", "selected_algorithm", "created_at",
        ]
        read_only_fields = fields
