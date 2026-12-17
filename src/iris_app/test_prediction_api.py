"""Tahmin sayfası, PredictionHistory modeli ve REST API testleri (Kişi 5)."""
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from .models import IrisSample, PredictionHistory
from .tests import make, make_user

SETOSA = {"sepal_length": 5.1, "sepal_width": 3.5, "petal_length": 1.4, "petal_width": 0.2}


class PredictPageTests(TestCase):
    """Web tarafındaki tahmin sayfası."""

    def test_requires_login(self):
        r = self.client.get(reverse("iris_app:predict"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r["Location"])

    def test_reader_can_predict_and_history_is_saved(self):
        user = make_user("okur", "Reader")
        self.client.force_login(user)
        r = self.client.post(reverse("iris_app:predict"), SETOSA)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Iris-setosa")
        h = PredictionHistory.objects.get()
        self.assertEqual(h.user, user)
        self.assertEqual(h.consensus, "Iris-setosa")

    def test_invalid_input_is_rejected(self):
        self.client.force_login(make_user("okur", "Reader"))
        self.client.post(reverse("iris_app:predict"), {**SETOSA, "sepal_length": 99})
        self.assertEqual(PredictionHistory.objects.count(), 0)

    def test_users_see_only_their_own_history(self):
        a, b = make_user("a", "Reader"), make_user("b", "Reader")
        self.client.force_login(a)
        self.client.post(reverse("iris_app:predict"), SETOSA)
        self.client.force_login(b)
        r = self.client.get(reverse("iris_app:predict"))
        self.assertEqual(len(r.context["history"]), 0)


class ApiTests(TestCase):
    def setUp(self):
        self.writer = APIClient()
        self.writer.force_authenticate(make_user("yazar", "Writer"))
        self.reader = APIClient()
        self.reader.force_authenticate(make_user("okur", "Reader"))
        self.anon = APIClient()
        self.list_url = reverse("api:sample-list")

    # --- CRUD ---
    def test_anonymous_gets_no_access(self):
        self.assertIn(self.anon.get(self.list_url).status_code, (401, 403))

    def test_writer_full_crud(self):
        payload = {**SETOSA, "species": "Iris-setosa"}
        r = self.writer.post(self.list_url, payload, format="json")
        self.assertEqual(r.status_code, 201)
        pk = r.data["id"]
        detail = reverse("api:sample-detail", args=[pk])
        self.assertEqual(self.writer.get(detail).data["species_display"], "Iris Setosa")
        self.assertEqual(self.writer.patch(detail, {"sepal_length": 6.0}, format="json").data["sepal_length"], 6.0)
        self.assertEqual(self.writer.delete(detail).status_code, 204)
        self.assertEqual(IrisSample.objects.count(), 0)

    def test_reader_can_read_but_not_write(self):
        s = make()
        detail = reverse("api:sample-detail", args=[s.pk])
        self.assertEqual(self.reader.get(self.list_url).status_code, 200)
        self.assertEqual(self.reader.get(detail).status_code, 200)
        self.assertEqual(self.reader.post(self.list_url, {**SETOSA, "species": "Iris-setosa"}, format="json").status_code, 403)
        self.assertEqual(self.reader.patch(detail, {"sepal_length": 6.0}, format="json").status_code, 403)
        self.assertEqual(self.reader.delete(detail).status_code, 403)
        self.assertEqual(IrisSample.objects.count(), 1)

    def test_validation_errors_return_400(self):
        r = self.writer.post(self.list_url, {**SETOSA, "sepal_length": -1, "species": "Iris-setosa"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("sepal_length", r.data)
        r = self.writer.post(self.list_url, {**SETOSA, "species": "gul"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_list_supports_filters(self):
        make()
        make(species="Iris-virginica", sepal_length=7.7)
        r = self.reader.get(self.list_url, {"species": "Iris-virginica"})
        self.assertEqual(r.data["count"], 1)
        r = self.reader.get(self.list_url, {"sepal_length_min": 5.0})
        self.assertEqual(r.data["count"], 2)

    # --- Tahmin ---
    def test_predict_endpoint(self):
        r = self.reader.post(reverse("api:predict"), SETOSA, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["consensus"], "Iris-setosa")
        self.assertEqual(set(r.data["predictions"]), {"knn", "decision_tree", "random_forest"})
        self.assertEqual(PredictionHistory.objects.count(), 1)

    def test_predict_validation(self):
        r = self.reader.post(reverse("api:predict"), {"sepal_length": 5}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_predict_for_existing_sample_links_history(self):
        s = make()
        r = self.reader.post(reverse("api:sample-predict", args=[s.pk]))
        self.assertEqual(r.status_code, 201)
        self.assertEqual(PredictionHistory.objects.get().sample, s)
        self.assertEqual(s.predictions.count(), 1)  # ForeignKey ters ilişkisi

    def test_history_is_private_per_user(self):
        self.reader.post(reverse("api:predict"), SETOSA, format="json")
        url = reverse("api:prediction-list")
        self.assertEqual(self.reader.get(url).data["count"], 1)
        self.assertEqual(self.writer.get(url).data["count"], 0)

    def test_model_metrics(self):
        r = self.reader.get(reverse("api:models"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(set(r.data), {"knn", "decision_tree", "random_forest"})
