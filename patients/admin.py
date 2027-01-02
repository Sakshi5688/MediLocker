from django.contrib import admin

from .models import SmartCard


@admin.register(SmartCard)
class SmartCardAdmin(admin.ModelAdmin):
    list_display = ("card_number", "patient", "status", "issued_at")
    list_filter = ("status",)
    exclude = ("token",)
    readonly_fields = ("card_number", "patient", "issued_by", "blocked_at")

    def has_add_permission(self, request):
        return False
