from django.contrib.auth.password_validation import validate_password
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from .captcha import verify_captcha
from .models import Referral, User
from .validators import validate_nickname


class UserProfileSerializer(serializers.ModelSerializer):
    """Shapes exactly onto src/types.ts UserProfile. Field names are
    snake_case here on purpose — djangorestframework-camel-case converts the
    whole response tree (including nested `stats` dict keys) to camelCase
    automatically, so avatar_url -> avatarUrl, joined_date -> joinedDate,
    matches_played -> matchesPlayed, etc. without manual mapping.
    """

    id = serializers.SerializerMethodField()
    email = serializers.SerializerMethodField()
    clans = serializers.SerializerMethodField()
    stats = serializers.SerializerMethodField()
    joined_date = serializers.SerializerMethodField()
    # is_premium is deliberately read-only here — it must never be
    # settable by the user themselves (granted only via admin action /
    # a real payment webhook, see apps.moderation.admin / apps.payments).
    is_premium = serializers.BooleanField(read_only=True)
    # Read-only: an uploaded `avatar` file takes priority over a legacy
    # pasted `avatar_url`. Changing either now only happens through
    # ProfileEditView's once-per-30-days self-edit flow, not here.
    avatar_url = serializers.SerializerMethodField()
    last_profile_edit_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id", "email", "nickname", "avatar_url", "country",
            "clans", "stats", "joined_date", "is_online", "preferred_language",
            "steam_id", "is_premium", "last_profile_edit_at",
        ]
        extra_kwargs = {
            "steam_id": {"required": False, "allow_null": True, "allow_blank": True},
        }

    def validate_steam_id(self, value):
        # SteamID64s are 17-digit numeric strings (spec: skinchanger needs
        # this to match a connecting CS2 player to a Syvantra account —
        # see apps.skins). Uniqueness is already enforced by the model
        # field itself, DRF adds that validator automatically.
        if not value:
            return value
        if not value.isdigit() or not (15 <= len(value) <= 20):
            raise serializers.ValidationError(
                _("SteamID64 formati noto'g'ri — faqat raqamlardan iborat bo'lishi kerak.")
            )
        return value

    def get_id(self, obj):
        return str(obj.pk)

    def get_avatar_url(self, obj):
        if obj.avatar:
            request = self.context.get("request")
            url = obj.avatar.url
            return request.build_absolute_uri(url) if request else url
        return obj.avatar_url

    def get_email(self, obj):
        return obj.email

    def get_clans(self, obj):
        return list(
            obj.clan_memberships.select_related("clan").values_list("clan__tag", flat=True)
        )

    def get_joined_date(self, obj):
        return obj.date_joined.date().isoformat()

    def get_stats(self, obj):
        from apps.matches.services import compute_user_stats

        return compute_user_stats(obj)


class PublicUserProfileSerializer(UserProfileSerializer):
    """Used for GET /players/{nickname}/ — never exposes the real email,
    hardware_id, or steam_id (hardware_id isn't in `fields` at all; email
    is masked to a synthetic placeholder; steam_id is dropped below — a
    real SteamID64 can be used to look up someone's Steam profile, so it's
    only ever returned from the authenticated self-view). Doc §Bosqich 3:
    "boshqa foydalanuvchining shaxsiy ma'lumotlari... public endpoint
    orqali hech qachon ko'rinmasin."
    """

    class Meta(UserProfileSerializer.Meta):
        fields = [f for f in UserProfileSerializer.Meta.fields if f != "steam_id"]

    def get_email(self, obj):
        return f"{obj.nickname.lower()}@syvantra.com"


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    nickname = serializers.CharField(max_length=20)
    referral_code = serializers.CharField(required=False, allow_blank=True, write_only=True)
    captcha_token = serializers.CharField(required=False, allow_blank=True, write_only=True)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(_("Bu email allaqachon ro'yxatdan o'tgan."))
        return value

    def validate_nickname(self, value):
        validate_nickname(value)
        if User.objects.filter(nickname__iexact=value).exists():
            raise serializers.ValidationError(_("Bu nickname band."))
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate(self, attrs):
        if not verify_captcha(attrs.get("captcha_token")):
            raise serializers.ValidationError({"captcha_token": _("Captcha tekshiruvidan o'tmadi.")})
        return attrs

    def create(self, validated_data):
        referral_code = validated_data.pop("referral_code", None)
        validated_data.pop("captcha_token", None)
        user = User.objects.create_user(
            email=validated_data["email"],
            nickname=validated_data["nickname"],
            password=validated_data["password"],
        )
        if referral_code:
            referrer = User.objects.filter(referral_code=referral_code).exclude(pk=user.pk).first()
            if referrer:
                Referral.objects.create(referrer=referrer, referred_user=user)
        return user


class ProfileEditSerializer(serializers.Serializer):
    """PATCH /auth/me/profile-edit/ — nickname + avatar together, as the
    one self-service "edit profile" action (spec: "1 oyda 1 marta
    o'zgartira olsin"). The 30-day cooldown itself is enforced in the view
    (needs `request.user.last_profile_edit_at`, not just field validation).
    """

    nickname = serializers.CharField(max_length=20, required=False)
    avatar = serializers.ImageField(required=False)

    def validate_nickname(self, value):
        validate_nickname(value)
        user = self.context["request"].user
        if User.objects.filter(nickname__iexact=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError(_("Bu nickname band."))
        return value

    def validate(self, attrs):
        if not attrs.get("nickname") and not attrs.get("avatar"):
            raise serializers.ValidationError(_("Hech narsa o'zgartirilmadi — nickname yoki rasm kiriting."))
        return attrs


class LoginSerializer(serializers.Serializer):
    nickname = serializers.CharField()
    password = serializers.CharField(write_only=True)
    captcha_token = serializers.CharField(required=False, allow_blank=True, write_only=True)
    otp_token = serializers.CharField(required=False, allow_blank=True, write_only=True)


class TwoFactorSetupResponseSerializer(serializers.Serializer):
    secret = serializers.CharField()
    provisioning_uri = serializers.CharField()


class TwoFactorConfirmSerializer(serializers.Serializer):
    token = serializers.CharField()
