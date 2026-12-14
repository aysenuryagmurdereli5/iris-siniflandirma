"""CSV içe / dışa aktarma yardımcıları."""
import csv
import io

from .models import BotanicalLocation, IrisSample

CSV_HEADER = ["id", "sepal_length", "sepal_width", "petal_length", "petal_width", "species", "location"]
REQUIRED_COLUMNS = ["sepal_length", "sepal_width", "petal_length", "petal_width", "species"]
VALID_SPECIES = {code for code, _ in IrisSample.SPECIES_CHOICES}


class CSVImportError(Exception):
    """Dosya yapısı tamamen okunamadığında fırlatılır."""


def write_csv(response, queryset):
    """Queryset'i HTTP response'a CSV olarak yazar (Excel için UTF-8 BOM'lu)."""
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(CSV_HEADER)
    for s in queryset.select_related("location"):
        writer.writerow([
            s.pk, s.sepal_length, s.sepal_width, s.petal_length, s.petal_width,
            s.species, s.location.name if s.location else "",
        ])
    return response


def _normalize_species(raw):
    value = (raw or "").strip()
    if not value:
        return None
    candidate = value if value.startswith("Iris-") else f"Iris-{value.lower()}"
    candidate = candidate[:5] + candidate[5:].lower()
    return candidate if candidate in VALID_SPECIES else None


def _to_float(raw):
    return float(str(raw).strip().replace(",", "."))


def parse_csv(uploaded_file):
    """Yüklenen dosyayı doğrular. (geçerli_satırlar, hatalar) döner; veritabanına yazmaz."""
    try:
        text = uploaded_file.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise CSVImportError("Dosya UTF-8 olarak okunamadı.")
    if not text.strip():
        raise CSVImportError("Dosya boş.")

    try:
        dialect = csv.Sniffer().sniff(text[:2048], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    reader.fieldnames = [(h or "").strip().lower() for h in (reader.fieldnames or [])]

    missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
    if missing:
        raise CSVImportError("Eksik sütun(lar): " + ", ".join(missing))

    rows, errors = [], []
    for line_no, row in enumerate(reader, start=2):
        if not any((v or "").strip() for v in row.values() if isinstance(v, str)):
            continue  # boş satır
        try:
            values = {c: _to_float(row[c]) for c in REQUIRED_COLUMNS[:4]}
        except (ValueError, TypeError, KeyError):
            errors.append(f"Satır {line_no}: ölçüm değerleri sayı olmalıdır.")
            continue
        if any(not (0 < v <= 20) for v in values.values()):
            errors.append(f"Satır {line_no}: ölçümler 0 ile 20 cm arasında olmalıdır.")
            continue
        species = _normalize_species(row.get("species"))
        if species is None:
            errors.append(f"Satır {line_no}: geçersiz tür '{row.get('species', '')}'.")
            continue
        values["species"] = species
        values["location_name"] = (row.get("location") or "").strip()
        rows.append(values)
    return rows, errors


def import_rows(rows):
    """Doğrulanmış satırları tek seferde veritabanına yazar. Eklenen kayıt sayısını döner."""
    cache = {}
    objects = []
    for r in rows:
        name = r.pop("location_name")
        location = None
        if name:
            location = cache.get(name) or BotanicalLocation.objects.filter(name__iexact=name).first()
            cache[name] = location  # bulunamazsa None: kayıt istasyonsuz eklenir
        objects.append(IrisSample(location=location, **r))
    IrisSample.objects.bulk_create(objects)
    return len(objects)