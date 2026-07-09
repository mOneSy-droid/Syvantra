from django.contrib import admin

from .models import UserSkinSelection, WeaponSkin


@admin.register(WeaponSkin)
class WeaponSkinAdmin(admin.ModelAdmin):
    list_display = ("name", "weapon_classname", "paint_kit_id", "is_active", "display_order")
    list_editable = ("is_active", "display_order")
    list_filter = ("is_active", "weapon_classname")
    search_fields = ("name", "weapon_classname")


@admin.register(UserSkinSelection)
class UserSkinSelectionAdmin(admin.ModelAdmin):
    """Read-only — written exclusively via the /skins/my-selections/
    API by the premium user themselves."""

    list_display = ("user", "weapon_classname", "skin", "updated_at")
    search_fields = ("user__nickname",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
