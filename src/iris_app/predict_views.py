"""Tahmin sayfası (Kişi 5): kullanıcı 4 ölçümü girer, üç algoritmanın tahminini görür."""
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from . import ml
from .models import PredictionHistory


class PredictionForm(forms.Form):
    """Tahmin için girilen 4 ölçüm. Değer aralığı kayıt formundaki kuralla aynı (0-20 cm)."""

        algorithm = forms.ChoiceField(
        label="Algoritma",
        choices=[
            ("decision_tree", "Decision Tree"),
            ("knn", "KNN"),
            ("random_forest", "Random Forest"),
        ],
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        labels = {
            "sepal_length": "Sepal Length (cm)", "sepal_width": "Sepal Width (cm)",
            "petal_length": "Petal Length (cm)", "petal_width": "Petal Width (cm)",
        }
        for name in ml.FEATURES:
            self.fields[name] = forms.FloatField(
                label=labels[name], min_value=0.1, max_value=20,
                widget=forms.NumberInput(attrs={"step": "0.1", "min": "0.1", "max": "20"}),
            )


@login_required
def predict_view(request):
    """Reader ve Writer ikisi de tahmin yapabilir (iris kayıtlarını değiştirmediği için)."""
    form = PredictionForm(request.POST or None)
    result = None
    selected = None

    if request.method == "POST" and form.is_valid():
        values = form.cleaned_data.copy()
        algo = values.pop("algorithm")
        result = ml.predict(**values)
        PredictionHistory.record(request.user, values, result)
        p = result["predictions"].get(algo)
        if p:
            selected = {
                "label": p["label"],
                "species": p["species"],
                "confidence": round(p["confidence"] * 100, 1),
            }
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
        "result_rows": result_rows,
        "history": history[:10],
        "metrics_rows": metrics_rows,
        "selected": selected,

    })
