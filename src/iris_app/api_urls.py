from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api_views

app_name = "api"

# Router, ViewSet'ler için /samples/, /samples/<id>/ gibi adresleri otomatik üretir
router = DefaultRouter()
router.register("samples", api_views.IrisSampleViewSet, basename="sample")
router.register("predictions", api_views.PredictionHistoryViewSet, basename="prediction")

urlpatterns = [
    path("predict/", api_views.PredictView.as_view(), name="predict"),
    path("models/", api_views.ModelMetricsView.as_view(), name="models"),
    path("", include(router.urls)),
]
