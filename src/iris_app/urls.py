from django.urls import path

from . import views

app_name = "iris_app"

urlpatterns = [
    path("", views.sample_list, name="sample_list"),
    path("ekle/", views.sample_create, name="sample_create"),
    path("toplu-sil/", views.sample_bulk_delete, name="sample_bulk_delete"),
    path("csv/disa-aktar/", views.csv_export, name="csv_export"),
    path("csv/ice-aktar/", views.csv_import, name="csv_import"),
    path("<int:pk>/", views.sample_detail, name="sample_detail"),
    path("<int:pk>/duzenle/", views.sample_update, name="sample_update"),
    path("<int:pk>/sil/", views.sample_delete, name="sample_delete"),
]