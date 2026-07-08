from django.contrib import admin

from .models import Clan, ClanMembership


class ClanMembershipInline(admin.TabularInline):
    model = ClanMembership
    extra = 0


@admin.register(Clan)
class ClanAdmin(admin.ModelAdmin):
    list_display = ("tag", "name", "clan_type", "owner", "member_count", "is_verified", "created_at")
    list_filter = ("clan_type", "is_verified")
    search_fields = ("name", "tag", "owner__nickname")
    inlines = [ClanMembershipInline]
    actions = ["verify_clans", "unverify_clans"]

    @admin.action(description="Mark selected clans as verified (professional jamoa)")
    def verify_clans(self, request, queryset):
        queryset.update(is_verified=True)

    @admin.action(description="Remove verified status")
    def unverify_clans(self, request, queryset):
        queryset.update(is_verified=False)
