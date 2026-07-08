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

    class Meta:
        model = User
        fields = [
            "id", "email", "nickname", "avatar_url", "country",
            "clans", "stats", "joined_date", "is_online", "preferred_language",
        ]

    def get_id(self, obj):
        return str(obj.pk)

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
    """Used for GET /players/{nickname}/ — never exposes the real email or
    hardware_id (hardware_id isn't in `fields` at all; email is masked to a
    synthetic placeholder). Doc §Bosqich 3: "boshqa foydalanuvchining
    shaxsiy ma'lumotlari... public endpoint orqali hech qachon ko'rinmasin."
    """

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
