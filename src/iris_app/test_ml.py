"""ML modülünün testleri (Kişi 5)."""
from django.test import TestCase

from . import ml

# Klasik Iris örnekleri: her türden tipik bir çiçek
SETOSA = (5.1, 3.5, 1.4, 0.2)
VERSICOLOR = (6.0, 2.9, 4.5, 1.5)
VIRGINICA = (6.9, 3.1, 5.8, 2.2)


class MLTests(TestCase):
    def test_dataset_analysis(self):
        info = ml.analyze_dataset()
        self.assertEqual(info["samples"], 150)
        self.assertEqual(info["missing_values"], 0)
        self.assertEqual(set(info["class_counts"].values()), {50})

    def test_all_three_algorithms_are_accurate(self):
        metrics = ml.train_all()
        self.assertEqual(set(metrics), {"knn", "decision_tree", "random_forest"})
        for key, m in metrics.items():
            self.assertGreater(m["test_accuracy"], 0.9, key)
            self.assertGreater(m["cv_accuracy"], 0.9, key)

    def test_predict_each_species(self):
        for values, expected in [(SETOSA, "Iris-setosa"), (VERSICOLOR, "Iris-versicolor"), (VIRGINICA, "Iris-virginica")]:
            result = ml.predict(*values)
            self.assertEqual(result["consensus"], expected)
            self.assertEqual(len(result["predictions"]), 3)
            for p in result["predictions"].values():
                self.assertTrue(0 < p["confidence"] <= 1)
