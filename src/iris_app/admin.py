from django.contrib import admin
from .models import BotanicalLocation, IrisSample


@admin.register(BotanicalLocation)
class BotanicalLocationAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'region', 'climate_type', 'soil_ph', 'established_date')
    search_fields = ('name', 'region', 'climate_type')
    list_filter = ('climate_type', 'region')
    ordering = ('name',)


@admin.register(IrisSample)
class IrisSampleAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'species',
        'sepal_length',
        'sepal_width',
        'petal_length',
        'petal_width',
        'location',
        'created_at',
    )
    list_filter = ('species', 'location')
    search_fields = ('species', 'location__name')
    list_editable = ('species',)
    ordering = ('id',)