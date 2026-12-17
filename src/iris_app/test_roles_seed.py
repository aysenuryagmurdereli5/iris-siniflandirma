"""Rol bilgisi (is_writer) ve seed_demo komutu testleri."""
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import BotanicalLocation, IrisSample
from .tests import make, make_user


class RoleVisibilityTests(TestCase):
    """Writer ve Reader farkı arayüzde görünmeli (ödev: yetki farkları arayüzden görülebilmeli)."""

    def test_reader_does_not_see_write_links(self):
        make()
        self.client.force_login(make_user("okur", "Reader"))
        r = self.client.get(reverse("iris_app:sample_list"))
        self.assertFalse(r.context["is_writer"])
        self.assertNotContains(r, reverse("iris_app:sample_create"))
        self.assertContains(r, "Reader (Gözlemci)")

    def test_writer_sees_write_links(self):
        make()
        self.client.force_login(make_user("yazar", "Writer"))
        r = self.client.get(reverse("iris_app:sample_list"))
        self.assertTrue(r.context["is_writer"])
        self.assertContains(r, reverse("iris_app:sample_create"))

    def test_user_in_several_groups_is_still_writer(self):
        """Eski şablon sadece ilk grubu kontrol ediyordu; artık sıra önemli değil."""
        user = make_user("karma", "Reader")
        user.groups.add(Group.objects.get_or_create(name="Writer")[0])
        self.client.force_login(user)
        self.assertTrue(self.client.get(reverse("iris_app:sample_list")).context["is_writer"])


class SeedCommandTests(TestCase):
    def test_seed_is_idempotent(self):
        call_command("seed_demo", "--users", verbosity=0)
        call_command("seed_demo", verbosity=0)
        self.assertEqual(IrisSample.objects.count(), 150)
        self.assertEqual(BotanicalLocation.objects.count(), 3)
        self.assertTrue(Group.objects.filter(name="Writer").exists())
        self.assertTrue(Group.objects.filter(name="Reader").exists())
