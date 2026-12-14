from django import forms
from django.db.models import Q

from .models import BotanicalLocation, IrisSample
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User, Group
MEASUREMENT_FIELDS = ["sepal_length", "sepal_width", "petal_length", "petal_width"]


class IrisSampleForm(forms.ModelForm):
    """Create / Update formu (Iris kaydı)."""

    class Meta:
        model = IrisSample
        fields = ["location", *MEASUREMENT_FIELDS, "species"]
        widgets = {f: forms.NumberInput(attrs={"step": "0.1", "min": "0"}) for f in MEASUREMENT_FIELDS}

    def clean(self):
        cleaned = super().clean()
        for field in MEASUREMENT_FIELDS:
            value = cleaned.get(field)
            if value is not None and not (0 < value <= 20):
                self.add_error(field, "Değer 0 ile 20 cm arasında olmalıdır.")
        return cleaned


class IrisFilterForm(forms.Form):
    """Arama ve filtreleme formu (GET ile çalışır)."""

    SORT_CHOICES = [
        ("id", "ID (artan)"),
        ("-id", "ID (azalan)"),
        ("species", "Tür (A-Z)"),
        ("sepal_length", "Sepal Length (artan)"),
        ("-sepal_length", "Sepal Length (azalan)"),
        ("petal_length", "Petal Length (artan)"),
        ("-petal_length", "Petal Length (azalan)"),
        ("-created_at", "En yeni eklenen"),
    ]

    q = forms.CharField(required=False, label="Ara", widget=forms.TextInput(attrs={"placeholder": "ID, tür veya istasyon adı"}))
    species = forms.ChoiceField(required=False, label="Tür", choices=[("", "Tümü"), *IrisSample.SPECIES_CHOICES])
    location = forms.ModelChoiceField(required=False, label="İstasyon", queryset=BotanicalLocation.objects.all(), empty_label="Tümü")
    sepal_length_min = forms.FloatField(required=False, label="Sepal Length min")
    sepal_length_max = forms.FloatField(required=False, label="Sepal Length max")
    sepal_width_min = forms.FloatField(required=False, label="Sepal Width min")
    sepal_width_max = forms.FloatField(required=False, label="Sepal Width max")
    petal_length_min = forms.FloatField(required=False, label="Petal Length min")
    petal_length_max = forms.FloatField(required=False, label="Petal Length max")
    petal_width_min = forms.FloatField(required=False, label="Petal Width min")
    petal_width_max = forms.FloatField(required=False, label="Petal Width max")
    sort = forms.ChoiceField(required=False, label="Sırala", choices=SORT_CHOICES)

    def filter_queryset(self, queryset):
        """Geçerli filtreleri queryset'e uygular. Form geçersizse queryset değişmez."""
        if not self.is_valid():
            return queryset
        data = self.cleaned_data

        q = (data.get("q") or "").strip()
        if q:
            cond = Q(species__icontains=q) | Q(location__name__icontains=q)
            if q.lstrip("#").isdigit():
                cond |= Q(pk=int(q.lstrip("#")))
            queryset = queryset.filter(cond)

        if data.get("species"):
            queryset = queryset.filter(species=data["species"])
        if data.get("location"):
            queryset = queryset.filter(location=data["location"])

        for field in MEASUREMENT_FIELDS:
            low, high = data.get(f"{field}_min"), data.get(f"{field}_max")
            if low is not None:
                queryset = queryset.filter(**{f"{field}__gte": low})
            if high is not None:
                queryset = queryset.filter(**{f"{field}__lte": high})

        return queryset.order_by(data.get("sort") or "id")


class CSVImportForm(forms.Form):
    file = forms.FileField(label="CSV dosyası")

    def clean_file(self):
        f = self.cleaned_data["file"]
        if not f.name.lower().endswith(".csv"):
            raise forms.ValidationError("Lütfen .csv uzantılı bir dosya seçin.")
        if f.size > 2 * 1024 * 1024:
            raise forms.ValidationError("Dosya boyutu en fazla 2 MB olabilir.")
        return f

class CustomUserCreationForm(UserCreationForm):
    ROLE_CHOICES = [
        ('Writer', 'Writer (Veri Ekleme, Düzenleme, Silme ve CSV İçe Aktarma Yetkili)'),
        ('Reader', 'Reader (Sadece Listeleme, Detay ve Arama Yetkili)'),
    ]
    email = forms.EmailField(required=True, label="E-posta Adresi")
    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        required=True,
        label="Kullanıcı Rolü",
        widget=forms.RadioSelect
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'role')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            role_name = self.cleaned_data['role']
            group, created = Group.objects.get_or_create(name=role_name)
            user.groups.add(group)
        return user