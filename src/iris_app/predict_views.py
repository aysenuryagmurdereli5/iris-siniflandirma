"""Tahmin sayfası (Kişi 5): kullanıcı 4 ölçümü girer, bir algoritma seçer ve tahmini görür."""
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from . import ml
from .models import PredictionHistory


class PredictionForm(forms.Form):
    """Tahmin için girilen 4 ölçüm + algoritma seçimi. Değer aralığı kayıt formundaki kuralla aynı (0-20 cm)."""

    LABELS = {
        "sepal_length": "Sepal Length (cm)", "sepal_width": "Sepal Width (cm)",
        "petal_length": "Petal Length (cm)", "petal_width": "Petal Width (cm)",
    }

    # Seçenekler ml.ALGORITHMS'ten gelir: yeni algoritma eklenince form kendiliğinden güncellenir
    algorithm = forms.ChoiceField(label="Algoritma", choices=ml.ALGORITHM_CHOICES)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ml.FEATURES:
            self.fields[name] = forms.FloatField(
                label=self.LABELS[name], min_value=0.1, max_value=20,
                widget=forms.NumberInput(attrs={"step": "0.1", "min": "0.1", "max": "20"}),
            )
        # Ekranda önce 4 ölçüm, en sonda algoritma seçimi görünsün
        self.order_fields([*ml.FEATURES, "algorithm"])


@login_required
def predict_view(request):
    """Reader ve Writer ikisi de tahmin yapabilir (iris kayıtlarını değiştirmediği için)."""
    form = PredictionForm(request.POST or None)
    result = None
    selected = None

    if request.method == "POST" and form.is_valid():
        values = dict(form.cleaned_data)
        algorithm = values.pop("algorithm")
        result = ml.predict(**values)
        # Kullanıcının seçtiği algoritmanın tahmini ana sonuç olarak gösterilir
        chosen = result["predictions"][algorithm]
        selected = {
            "label": chosen["label"], "species": chosen["species"],
            "confidence": round(chosen["confidence"] * 100, 1),
        }
        PredictionHistory.record(request.user, values, result, algorithm=algorithm)
        messages.success(request, "Tahmin yapıldı ve geçmişe kaydedildi.")

    # Kullanıcı kendi geçmişini görür (superuser hepsini görür)
    history = PredictionHistory.objects.select_related("user")
    if not request.user.is_superuser:
        history = history.filter(user=request.user)

    # Şablonda yüzde göstermek için sayıları burada hazırlıyoruz (0.9737 -> 97.4)
    metrics_rows = [
        {"label": m["label"], "test": round(m["test_accuracy"] * 100, 1), "cv": round(m["cv_accuracy"] * 100, 1)}
        for m in ml.get_metrics().values()
    ]
    result_rows = []
    if result:
        result_rows = [
            {"label": p["label"], "species": p["species"], "confidence": round(p["confidence"] * 100, 1)}
            for p in result["predictions"].values()
        ]

    return render(request, "iris_app/predict.html", {
        "form": form,
        "result": result,
        "selected": selected,
        "result_rows": result_rows,
        "history": history[:10],
        "metrics_rows": metrics_rows,
    })
