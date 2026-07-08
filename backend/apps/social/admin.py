from django.contrib import admin

from .models import Friendship, Party, PartyChatMessage, PartyMembership


@admin.register(Friendship)
class FriendshipAdmin(admin.ModelAdmin):
    list_display = ("from_user", "to_user", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("from_user__nickname", "to_user__nickname")


class PartyMembershipInline(admin.TabularInline):
    model = PartyMembership
    extra = 0


@admin.register(Party)
class PartyAdmin(admin.ModelAdmin):
    list_display = ("id", "leader", "status", "member_count", "created_at")
    list_filter = ("status",)
    search_fields = ("leader__nickname",)
    inlines = [PartyMembershipInline]


@admin.register(PartyChatMessage)
class PartyChatMessageAdmin(admin.ModelAdmin):
    list_display = ("party", "sender", "message", "created_at")
    search_fields = ("sender__nickname", "message")

    def has_add_permission(self, request):
        return False
