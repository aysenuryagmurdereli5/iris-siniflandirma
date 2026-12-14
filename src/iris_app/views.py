from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import csv_utils
from .forms import CSVImportForm, CustomUserCreationForm, IrisFilterForm, IrisSampleForm
from .models import IrisSample

PAGE_SIZE = 15


def is_writer(user):
    """Kullanıcının Writer grubunda veya superuser olup olmadığını kontrol eder."""
    return user.is_authenticated and (user.groups.filter(name="Writer").exists() or user.is_superuser)


def _filtered_queryset(request):
    form = IrisFilterForm(request.GET or None)
    qs = IrisSample.objects.select_related("location")
    return form, (form.filter_queryset(qs) if request.GET else qs.order_by("id"))


@login_required
def sample_list(request):
    """Read: listeleme + arama/filtreleme + sayfalama (Reader ve Writer erişebilir)."""
    form, qs = _filtered_queryset(request)
    page = Paginator(qs, PAGE_SIZE).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "iris_app/sample_list.html", {
        "form": form,
        "page_obj": page,
        "total": page.paginator.count,
        "querystring": params.urlencode(),
    })


@login_required
def sample_detail(request, pk):
    """Read: detay (Reader ve Writer erişebilir)."""
    sample = get_object_or_404(IrisSample.objects.select_related("location"), pk=pk)
    return render(request, "iris_app/sample_detail.html", {"sample": sample})


@login_required
@user_passes_test(is_writer, login_url="access_denied")
def sample_create(request):
    """Create (Sadece Writer erişebilir)."""
    form = IrisSampleForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        sample = form.save()
        messages.success(request, f"Kayıt #{sample.pk} başarıyla eklendi.")
        return redirect("iris_app:sample_detail", pk=sample.pk)
    return render(request, "iris_app/sample_form.html", {"form": form, "title": "Yeni Iris Kaydı"})


@login_required
@user_passes_test(is_writer, login_url="access_denied")
def sample_update(request, pk):
    """Update (Sadece Writer erişebilir)."""
    sample = get_object_or_404(IrisSample, pk=pk)
    form = IrisSampleForm(request.POST or None, instance=sample)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Kayıt #{sample.pk} güncellendi.")
        return redirect("iris_app:sample_detail", pk=sample.pk)
    return render(request, "iris_app/sample_form.html", {"form": form, "title": f"Kayıt #{sample.pk} Düzenle", "sample": sample})


@login_required
@user_passes_test(is_writer, login_url="access_denied")
def sample_delete(request, pk):
    """Delete - onay sayfalı (Sadece Writer erişebilir)."""
    sample = get_object_or_404(IrisSample, pk=pk)
    if request.method == "POST":
        sample.delete()
        messages.success(request, f"Kayıt #{pk} silindi.")
        return redirect("iris_app:sample_list")
    return render(request, "iris_app/sample_confirm_delete.html", {"sample": sample})


@login_required
@user_passes_test(is_writer, login_url="access_denied")
@require_POST
def sample_bulk_delete(request):
    """Listeden seçilen kayıtları toplu siler (Sadece Writer erişebilir)."""
    ids = [i for i in request.POST.getlist("selected") if i.isdigit()]
    if not ids:
        messages.warning(request, "Silmek için en az bir kayıt seçin.")
    else:
        deleted, _ = IrisSample.objects.filter(pk__in=ids).delete()
        messages.success(request, f"{deleted} kayıt silindi.")
    return redirect(request.POST.get("next") or reverse("iris_app:sample_list"))


@login_required
def csv_export(request):
    """Aktif filtreyle eşleşen kayıtları CSV olarak indirir (Reader ve Writer erişebilir)."""
    _, qs = _filtered_queryset(request)
    stamp = timezone.localtime().strftime("%Y%m%d_%H%M")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="iris_{stamp}.csv"'
    return csv_utils.write_csv(response, qs)


@login_required
@user_passes_test(is_writer, login_url="access_denied")
def csv_import(request):
    """CSV içe aktarma (Sadece Writer erişebilir)."""
    form = CSVImportForm(request.POST or None, request.FILES or None)
    errors = []
    if request.method == "POST" and form.is_valid():
        try:
            rows, errors = csv_utils.parse_csv(form.cleaned_data["file"])
        except csv_utils.CSVImportError as exc:
            form.add_error("file", str(exc))
        else:
            if errors:
                messages.error(request, "Dosyada hatalar var; hiçbir kayıt eklenmedi.")
            elif not rows:
                form.add_error("file", "Dosyada eklenecek satır bulunamadı.")
            else:
                with transaction.atomic():
                    count = csv_utils.import_rows(rows)
                messages.success(request, f"{count} kayıt içe aktarıldı.")
                return redirect("iris_app:sample_list")
    return render(request, "iris_app/csv_import.html", {"form": form, "errors": errors[:50], "error_count": len(errors)})


def register_view(request):
    """Yeni kullanıcı kaydı ve rol ataması (Writer / Reader)."""
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Kayıt başarılı! Hoş geldin {user.username}.")
            return redirect("home")
    else:
        form = CustomUserCreationForm()
    return render(request, "auth_pages/register.html", {"form": form})


def access_denied_view(request):
    """Reader rolündeki kullanıcı yazma/silme işlemlerine erişmeye çalıştığında gösterilir."""
    return render(request, "auth_pages/access_denied.html", status=403)