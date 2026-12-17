"""REST API görünümleri (Kişi 5).

Adresler (hepsi /api/ altında):
  GET/POST        /api/samples/            liste (arama/filtre destekli) / yeni kayıt
  GET/PUT/PATCH/DELETE /api/samples/<id>/  tek kayıt
  POST            /api/samples/<id>/predict/  kayıtlı bir çiçeğin türünü tahmin et
  POST            /api/predict/            4 ölçümle tahmin
  GET             /api/predictions/        tahmin geçmişi
  GET             /api/models/             algoritmaların başarı oranları
"""
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.generics import GenericAPIView
from rest_framework.views import APIView

from . import ml
from .forms import IrisFilterForm
from .models import IrisSample, PredictionHistory
from .serializers import (
    IrisSampleSerializer, PredictionAlgorithmSerializer, PredictionHistorySerializer,
    PredictionInputSerializer,
)
from .views import is_writer


class IsWriterOrReadOnly(BasePermission):
    """Kişi 3'ün rol kuralının API karşılığı:
    giriş yapan herkes OKUYABİLİR (Reader + Writer), sadece Writer değiştirebilir/silebilir."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        return request.method in SAFE_METHODS or is_writer(request.user)


def _result_payload(history, result, algorithm):
    """Tahmin cevabı: kaydedilen geçmiş satırı + seçilen algoritmanın tahmini + üçünün sonucu."""
    data = dict(PredictionHistorySerializer(history).data)
    data["selected"] = {"algorithm": algorithm, **result["predictions"][algorithm]}
    data["predictions"] = result["predictions"]
    return data


class IrisSampleViewSet(viewsets.ModelViewSet):
    """Iris kayıtları için tam CRUD."""
    queryset = IrisSample.objects.select_related("location").order_by("id")
    serializer_class = IrisSampleSerializer
    permission_classes = [IsWriterOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        # Listede web sayfasındaki arama/filtre parametreleri aynen çalışır:
        # /api/samples/?species=Iris-setosa&sepal_length_min=5&q=ankara&sort=-id
        if self.action == "list":
            qs = IrisFilterForm(self.request.query_params).filter_queryset(qs)
        return qs

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def predict(self, request, pk=None):
        """Kayıtlı çiçeğin ölçümleriyle tahmin yapar (Reader da yapabilir) ve geçmişe yazar.
        İsteğe bağlı gövde: {"algorithm": "knn"}  (varsayılan random_forest)."""
        sample = self.get_object()
        options = PredictionAlgorithmSerializer(data=request.data)
        options.is_valid(raise_exception=True)
        algorithm = options.validated_data["algorithm"]
        values = {f: getattr(sample, f) for f in ml.FEATURES}
        result = ml.predict(**values)
        history = PredictionHistory.record(request.user, values, result, sample=sample, algorithm=algorithm)
        return Response(_result_payload(history, result, algorithm), status=status.HTTP_201_CREATED)


class PredictView(GenericAPIView):
    """4 ölçüm + algoritma ile tahmin:
    POST /api/predict/  gövde: {"sepal_length": 5.1, "sepal_width": 3.5, "petal_length": 1.4,
                               "petal_width": 0.2, "algorithm": "knn"}"""
    serializer_class = PredictionInputSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)  # hatalıysa otomatik 400 döner
        values = dict(serializer.validated_data)
        algorithm = values.pop("algorithm")
        result = ml.predict(**values)
        history = PredictionHistory.record(request.user, values, result, algorithm=algorithm)
        return Response(_result_payload(history, result, algorithm), status=status.HTTP_201_CREATED)


class PredictionHistoryViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Tahmin geçmişi (sadece okunur): herkes kendi geçmişini görür, superuser hepsini."""
    serializer_class = PredictionHistorySerializer

    def get_queryset(self):
        qs = PredictionHistory.objects.select_related("user")
        return qs if self.request.user.is_superuser else qs.filter(user=self.request.user)


class ModelMetricsView(APIView):
    """Üç algoritmanın test doğruluğu ve 5-kat çapraz doğrulama sonuçları."""

    def get(self, request):
        return Response(ml.get_metrics())
