from django.contrib import admin

from .models import RedirectRoute


@admin.register(RedirectRoute)
class RedirectRouteAdmin(admin.ModelAdmin):
    list_display = ('source_path', 'destination_path')
    search_fields = ('source_path', 'destination_path')
    ordering = ('source_path',)
