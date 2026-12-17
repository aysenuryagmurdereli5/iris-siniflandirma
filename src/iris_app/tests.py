from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .models import BotanicalLocation, IrisSample

VALID = {"sepal_length": 5.1, "sepal_width": 3.5, "petal_length": 1.4, "petal_width": 0.2, "species": "Iris-setosa"}


def make(**kw):
    return IrisSample.objects.create(**{**VALID, **kw})


def make_user(username, role):
    """Verilen rolde ("Writer" / "Reader") bir kullanıcı oluşturur."""
    user = User.objects.create_user(username=username, password="test-parola-123")
    user.groups.add(Group.objects.get_or_create(name=role)[0])
    return user


class WriterTestCase(TestCase):
    """Kişi 3 her sayfaya giriş zorunluluğu getirdiği için testler Writer olarak giriş yapar.
    Writer; listeleme, ekleme, düzenleme, silme ve CSV işlemlerinin hepsini yapabilir."""

    def setUp(self):
        self.client.force_login(make_user("yazar", "Writer"))


class CrudTests(WriterTestCase):
    def test_create(self):
        r = self.client.post(reverse("iris_app:sample_create"), VALID)
        self.assertEqual(IrisSample.objects.count(), 1)
        self.assertRedirects(r, reverse("iris_app:sample_detail", args=[IrisSample.objects.get().pk]))

    def test_create_rejects_out_of_range(self):
        r = self.client.post(reverse("iris_app:sample_create"), {**VALID, "sepal_length": -1})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(IrisSample.objects.count(), 0)

    def test_list_and_detail(self):
        s = make()
        self.assertContains(self.client.get(reverse("iris_app:sample_list")), "Iris Setosa")
        self.assertContains(self.client.get(reverse("iris_app:sample_detail", args=[s.pk])), "5,1")  # dil tr: ondalık virgül

    def test_update(self):
        s = make()
        self.client.post(reverse("iris_app:sample_update", args=[s.pk]), {**VALID, "sepal_length": 6.0})
        s.refresh_from_db()
        self.assertEqual(s.sepal_length, 6.0)

    def test_delete_requires_post(self):
        s = make()
        self.client.get(reverse("iris_app:sample_delete", args=[s.pk]))
        self.assertEqual(IrisSample.objects.count(), 1)
        self.client.post(reverse("iris_app:sample_delete", args=[s.pk]))
        self.assertEqual(IrisSample.objects.count(), 0)

    def test_bulk_delete(self):
        a, b, c = make(), make(), make()
        self.client.post(reverse("iris_app:sample_bulk_delete"), {"selected": [a.pk, b.pk]})
        self.assertEqual(list(IrisSample.objects.values_list("pk", flat=True)), [c.pk])

    def test_404(self):
        self.assertEqual(self.client.get(reverse("iris_app:sample_detail", args=[999])).status_code, 404)


class FilterTests(WriterTestCase):
    def setUp(self):
        super().setUp()  # önce Writer olarak giriş yap
        self.loc = BotanicalLocation.objects.create(name="Ankara Botanik", region="Ankara", established_date="2000-01-01")
        make(location=self.loc)
        make(species="Iris-virginica", sepal_length=7.7, petal_length=6.7)
        make(species="Iris-versicolor", sepal_length=5.9)

    def ids(self, **params):
        r = self.client.get(reverse("iris_app:sample_list"), params)
        return [s.pk for s in r.context["page_obj"]]

    def test_species(self):
        self.assertEqual(len(self.ids(species="Iris-virginica")), 1)

    def test_search_location_and_text(self):
        self.assertEqual(len(self.ids(q="ankara")), 1)
        self.assertEqual(len(self.ids(q="virg")), 1)

    def test_range(self):
        self.assertEqual(len(self.ids(sepal_length_min=5.5)), 2)
        self.assertEqual(len(self.ids(sepal_length_min=5.5, sepal_length_max=6)), 1)

    def test_sort(self):
        self.assertEqual(self.ids(sort="-sepal_length")[0], IrisSample.objects.get(species="Iris-virginica").pk)

    def test_pagination(self):
        for _ in range(20):
            make()
        r = self.client.get(reverse("iris_app:sample_list"), {"page": 2})
        self.assertEqual(len(r.context["page_obj"]), 8)


class CsvTests(WriterTestCase):
    def upload(self, text, name="a.csv"):
        return self.client.post(reverse("iris_app:csv_import"), {"file": SimpleUploadedFile(name, text.encode("utf-8-sig"))})

    def test_import_ok(self):
        BotanicalLocation.objects.create(name="Ege", region="İzmir", established_date="2001-01-01")
        self.upload("sepal_length,sepal_width,petal_length,petal_width,species,location\n5.1,3.5,1.4,0.2,setosa,ege\n7,3.2,4.7,1.4,Iris-versicolor,\n")
        self.assertEqual(IrisSample.objects.count(), 2)
        self.assertEqual(IrisSample.objects.get(species="Iris-setosa").location.name, "Ege")

    def test_import_semicolon_decimal_comma(self):
        self.upload("sepal_length;sepal_width;petal_length;petal_width;species\n5,1;3,5;1,4;0,2;setosa\n")
        self.assertEqual(IrisSample.objects.get().sepal_length, 5.1)

    def test_import_all_or_nothing(self):
        r = self.upload("sepal_length,sepal_width,petal_length,petal_width,species\n5.1,3.5,1.4,0.2,setosa\nabc,3.5,1.4,0.2,setosa\n5,3,1,0.2,rose\n")
        self.assertEqual(IrisSample.objects.count(), 0)
        self.assertEqual(r.context["error_count"], 2)

    def test_import_missing_column_and_bad_ext(self):
        self.upload("sepal_length,species\n5,setosa\n")
        self.upload("x", name="a.txt")
        self.assertEqual(IrisSample.objects.count(), 0)

    def test_export_roundtrip_and_filter(self):
        make()
        make(species="Iris-virginica")
        r = self.client.get(reverse("iris_app:csv_export"), {"species": "Iris-virginica"})
        body = r.content.decode("utf-8-sig")
        self.assertEqual(len(body.strip().splitlines()), 2)
        self.assertIn("attachment", r["Content-Disposition"])
        IrisSample.objects.all().delete()
        self.upload(body)
        self.assertEqual(IrisSample.objects.get().species, "Iris-virginica")

class AccessControlTests(TestCase):
    """Kişi 3'ün yetkilendirme kurallarının (giriş zorunlu, Reader sadece okur) testleri."""

    def test_anonymous_is_redirected_to_login(self):
        r = self.client.get(reverse("iris_app:sample_list"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r["Location"])

    def test_reader_can_read_and_export(self):
        self.client.force_login(make_user("okur", "Reader"))
        make()
        self.assertEqual(self.client.get(reverse("iris_app:sample_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("iris_app:csv_export")).status_code, 200)

    def test_reader_cannot_write(self):
        self.client.force_login(make_user("okur", "Reader"))
        s = make()
        # Reader yazma sayfalarına girmeye çalışınca "erişim reddedildi" sayfasına yönlenir
        for name, args in [("sample_create", []), ("sample_update", [s.pk]),
                           ("sample_delete", [s.pk]), ("csv_import", [])]:
            r = self.client.get(reverse(f"iris_app:{name}", args=args))
            self.assertEqual(r.status_code, 302, name)
            self.assertIn("access-denied", r["Location"], name)
        # POST ile de kayıt silinememeli
        self.client.post(reverse("iris_app:sample_delete", args=[s.pk]))
        self.assertEqual(IrisSample.objects.count(), 1)
