"""
Kullanım:  python manage.py train_models

Veri setini analiz eder, üç modeli eğitir ve başarı oranlarını ekrana yazdırır.
Rapor/sunum için çıktının ekran görüntüsü alınabilir.
"""
from django.core.management.base import BaseCommand

from iris_app import ml


class Command(BaseCommand):
    help = "Iris veri setini analiz eder ve KNN / Decision Tree / Random Forest modellerini eğitir."

    def handle(self, *args, **options):
        info = ml.analyze_dataset()
        self.stdout.write(self.style.MIGRATE_HEADING("Veri seti analizi"))
        self.stdout.write(f"  Örnek sayısı : {info['samples']}")
        self.stdout.write(f"  Eksik değer  : {info['missing_values']}")
        for species, count in info["class_counts"].items():
            self.stdout.write(f"  {species:<16}: {count} örnek")
        self.stdout.write("  Türlere göre ortalama ölçümler (cm):")
        for species, means in info["mean_by_species"].items():
            self.stdout.write(f"    {species:<16} {means}")

        self.stdout.write(self.style.MIGRATE_HEADING("\nModel eğitimi"))
        metrics = ml.train_all()
        self.stdout.write(f"  {'Algoritma':<15} {'Test doğruluğu':>15} {'5-kat CV':>10}")
        for m in metrics.values():
            self.stdout.write(f"  {m['label']:<15} {m['test_accuracy']:>15.2%} {m['cv_accuracy']:>10.2%}")
        self.stdout.write(self.style.SUCCESS(f"\nModeller kaydedildi: {ml.MODEL_DIR}"))
