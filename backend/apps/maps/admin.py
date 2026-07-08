from django.contrib import admin

from .models import MapBanAction, MapPool, MapVeto


@admin.register(MapPool)
class MapPoolAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "display_order")
    list_editable = ("is_active", "display_order")
    ordering = ("display_order", "name")


class MapBanActionInline(admin.TabularInline):
    model = MapBanAction
    extra = 0
    readonly_fields = ("map", "banned_by", "order", "created_at")

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MapVeto)
class MapVetoAdmin(admin.ModelAdmin):
    """Read-only visibility — a veto's state is driven entirely by
    MapVetoConsumer/apps.maps.services, not by admin edits."""

    list_display = ("match", "captain_a", "captain_b", "status", "turn", "picked_map", "created_at")
    list_filter = ("status",)
    inlines = [MapBanActionInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
