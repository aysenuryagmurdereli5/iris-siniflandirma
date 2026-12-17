"""
Makine öğrenmesi modülü (Kişi 5).

Bu dosya üç şey yapar:
  1. Iris veri setini hazırlar ve analiz eder (analyze_dataset)
  2. KNN, Decision Tree ve Random Forest modellerini eğitir/kaydeder (train_all)
  3. Kullanıcının girdiği 4 ölçüme göre tahmin yapar (predict)

Veri kaynağı olarak scikit-learn'ün içindeki klasik Iris veri seti (150 çiçek) kullanılır.
Eğitilen modeller `ml_models/` klasörüne joblib ile kaydedilir. Klasör yoksa ya da
modeller eksikse ilk tahminde otomatik yeniden eğitilir (birkaç yüz milisaniye sürer).
"""
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier

# Modellerin ve başarı ölçümlerinin saklandığı klasör
MODEL_DIR = Path(__file__).resolve().parent / "ml_models"
METRICS_FILE = MODEL_DIR / "metrics.json"

# Model alanlarıyla (IrisSample) aynı sıra ve isimler: kullanıcıdan bu 4 ölçüm alınır
FEATURES = ["sepal_length", "sepal_width", "petal_length", "petal_width"]

# sklearn'de sınıflar 0,1,2 olarak gelir; veritabanındaki tür adlarıyla eşleştiriyoruz
SPECIES = ["Iris-setosa", "Iris-versicolor", "Iris-virginica"]

# Kullanılacak algoritmalar: anahtar -> (görünen ad, model üreten fonksiyon)
# random_state sabit olduğu için her eğitimde aynı sonuç çıkar (tekrarlanabilirlik)
ALGORITHMS = {
    "knn": ("KNN", lambda: KNeighborsClassifier(n_neighbors=5)),
    "decision_tree": ("Decision Tree", lambda: DecisionTreeClassifier(max_depth=4, random_state=42)),
    "random_forest": ("Random Forest", lambda: RandomForestClassifier(n_estimators=100, random_state=42)),
}


def load_dataset():
    """Iris verisini (X: ölçümler, y: tür adı) pandas tablosu olarak döndürür."""
    data = load_iris()
    X = pd.DataFrame(data.data, columns=FEATURES)
    y = pd.Series([SPECIES[i] for i in data.target], name="species")
    return X, y


def analyze_dataset():
    """Veri setinin kısa analizi: kaç örnek var, her türde ölçümlerin ortalaması ne."""
    X, y = load_dataset()
    return {
        "samples": len(X),
        "class_counts": y.value_counts().to_dict(),  # her türden kaç örnek
        "missing_values": int(X.isna().sum().sum()),  # eksik veri var mı
        "mean_by_species": X.groupby(y).mean().round(2).to_dict(orient="index"),
    }


def train_all():
    """
    Üç modeli eğitir, test başarısını ölçer, modelleri ve ölçümleri diske kaydeder.

    Başarı iki şekilde ölçülür:
      - test_accuracy: verinin %25'i test için ayrılır, model bu hiç görmediği veride denenir
      - cv_accuracy: 5 parçalı çapraz doğrulama ortalaması (tek bir bölünmeye bağlı kalmamak için)
    """
    X, y = load_dataset()
    # stratify=y: her türden test setine eşit oranda düşsün
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    MODEL_DIR.mkdir(exist_ok=True)
    metrics = {}
    for key, (label, factory) in ALGORITHMS.items():
        model = factory()
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)
        metrics[key] = {
            "label": label,
            "test_accuracy": round(float(accuracy_score(y_test, predictions)), 4),
            "cv_accuracy": round(float(cross_val_score(factory(), X, y, cv=5).mean()), 4),
            "confusion_matrix": confusion_matrix(y_test, predictions, labels=SPECIES).tolist(),
        }
        # Kaydetmeden önce modeli TÜM veriyle yeniden eğitiriz: tahmin için en çok veriyi kullansın
        final_model = factory()
        final_model.fit(X, y)
        joblib.dump(final_model, MODEL_DIR / f"{key}.joblib")

    METRICS_FILE.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    return metrics


def get_metrics():
    """Kaydedilmiş başarı ölçümlerini döndürür (yoksa önce eğitir)."""
    if not METRICS_FILE.exists():
        return train_all()
    return json.loads(METRICS_FILE.read_text(encoding="utf-8"))


def _load_models():
    """Diskteki modelleri yükler; eksik varsa önce eğitir."""
    if not all((MODEL_DIR / f"{key}.joblib").exists() for key in ALGORITHMS):
        train_all()
    return {key: joblib.load(MODEL_DIR / f"{key}.joblib") for key in ALGORITHMS}


# Formlarda ve API'de seçenek olarak gösterilen (anahtar, görünen ad) listesi
ALGORITHM_CHOICES = [(key, label) for key, (label, _) in ALGORITHMS.items()]


def predict(sepal_length, sepal_width, petal_length, petal_width):
    """
    4 ölçüme göre üç algoritmayla tahmin yapar.

    Dönen sözlük:
      {
        "predictions": {"knn": {"label": "KNN", "species": "Iris-setosa", "confidence": 1.0}, ...},
        "consensus": "Iris-setosa",    # üç modelin çoğunluk oyu (eşitlikte Random Forest)
      }
    """
    values = [sepal_length, sepal_width, petal_length, petal_width]
    # DataFrame kullanmak sütun adlarını korur (sklearn uyarı vermesin diye)
    row = pd.DataFrame([values], columns=FEATURES)

    results = {}
    for key, model in _load_models().items():
        species = str(model.predict(row)[0])
        # predict_proba: modelin bu tahmine ne kadar güvendiği (0-1 arası)
        confidence = float(model.predict_proba(row).max())
        results[key] = {
            "label": ALGORITHMS[key][0],
            "species": species,
            "confidence": round(confidence, 4),
        }

    # Çoğunluk oyu: en çok tekrar eden tür; eşitlikte Random Forest'ın cevabı geçerli
    votes = [r["species"] for r in results.values()]
    consensus = max(set(votes), key=lambda s: (votes.count(s), s == results["random_forest"]["species"]))
    return {"predictions": results, "consensus": consensus}
