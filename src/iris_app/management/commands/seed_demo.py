"""
Kullanım:  python manage.py seed_demo [--users]

Demo / sunum için veritabanını hazırlar (tekrar çalıştırmak güvenlidir, çift kayıt oluşturmaz):
  1. Writer ve Reader rol gruplarını oluşturur
  2. Birkaç botanik gözlem istasyonu ekler
  3. sample_data/iris.csv içindeki 150 çiçeği içe aktarır (tablo boşsa) ve istasyonlara dağıtır
  4. --users verilirse demo kullanıcıları açar: yazar / okur  (parola: Demo12345!)
  5. ML modellerini eğitir
"""
import datetime
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from iris_app import csv_utils, ml
from iris_app.models import BotanicalLocation, IrisSample

STATIONS = [
    ("Ankara Botanik Bahçesi", "Ankara", "Karasal", 7.1, datetime.date(1998, 5, 12)),
    ("İstanbul Atatürk Arboretumu", "İstanbul", "Ilıman", 6.4, datetime.date(1996, 3, 1)),
    ("İzmir Doğal Yaşam Parkı", "İzmir", "Akdeniz", 6.8, datetime.date(2005, 9, 20)),
]
DEMO_PASSWORD = "Demo12345!"


class Command(BaseCommand):
    help = "Rol gruplarını, örnek istasyonları ve iris.csv verisini yükler; modelleri eğitir."

    def add_arguments(self, parser):
        parser.add_argument("--users", action="store_true", help="Demo kullanıcıları (yazar, okur) oluştur")

    def handle(self, *args, **options):
        for name in ("Writer", "Reader"):
            Group.objects.get_or_create(name=name)
        self.stdout.write("Rol grupları hazır: Writer, Reader")

        locations = []
        for name, region, climate, ph, date in STATIONS:
            loc, _ = BotanicalLocation.objects.get_or_create(
                name=name,
                defaults={"region": region, "climate_type": climate, "soil_ph": ph, "established_date": date},
            )
            locations.append(loc)
        self.stdout.write(f"İstasyon sayısı: {len(locations)}")

        if IrisSample.objects.exists():
            self.stdout.write("Iris kayıtları zaten var, CSV tekrar yüklenmedi.")
        else:
            with open(Path(settings.BASE_DIR) / "sample_data" / "iris.csv", "rb") as f:
                rows, errors = csv_utils.parse_csv(f)
            for i, row in enumerate(rows):
                row["location_name"] = locations[i % len(locations)].name  # istasyonlara sırayla dağıt
            count = csv_utils.import_rows(rows)
            self.stdout.write(self.style.SUCCESS(f"{count} iris kaydı içe aktarıldı ({len(errors)} hata)."))

        if options["users"]:
            for username, role in (("yazar", "Writer"), ("okur", "Reader")):
                user, created = User.objects.get_or_create(username=username, defaults={"email": f"{username}@example.com"})
                if created:
                    user.set_password(DEMO_PASSWORD)
                    user.save()
                user.groups.add(Group.objects.get(name=role))
            self.stdout.write(f"Demo kullanıcılar: yazar (Writer), okur (Reader) - parola: {DEMO_PASSWORD}")

        ml.train_all()
        self.stdout.write(self.style.SUCCESS("ML modelleri eğitildi. Hazır!"))
