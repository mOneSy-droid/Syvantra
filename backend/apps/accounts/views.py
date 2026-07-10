import base64
import urllib.parse
from datetime import timedelta

from django.contrib.auth import authenticate
from django.utils import timezone, translation
from django.utils.translation import gettext_lazy as _
from django_otp.plugins.otp_totp.models import TOTPDevice
from rest_framework import generics, permissions, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.throttles import RegisterRateThrottle

from .captcha import verify_captcha
from .models import User
from .serializers import (
    LoginSerializer,
    ProfileEditSerializer,
    PublicUserProfileSerializer,
    RegisterSerializer,
    TwoFactorConfirmSerializer,
    TwoFactorSetupResponseSerializer,
    UserProfileSerializer,
)

PROFILE_EDIT_COOLDOWN_DAYS = 30


def _issue_token_payload(user: User) -> dict:
    refresh = RefreshToken.for_user(user)
    return {
        "token": str(refresh.access_token),
        "refresh": str(refresh),
        "user": UserProfileSerializer(user).data,
    }


class RegisterView(generics.GenericAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [RegisterRateThrottle]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(_issue_token_payload(user), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """Relies on the global AnonRateThrottle (20/min, see REST_FRAMEWORK
    DEFAULT_THROTTLE_RATES) rather than the stricter "register" scope —
    login and registration are different abuse patterns and must not share
    a quota (spec §Bosqich 3 only mandates the strict limit for
    registration)."""

    serializer_class = LoginSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if not verify_captcha(data.get("captcha_token")):
            return Response({"detail": _("Captcha tekshiruvidan o'tmadi.")}, status=400)

        user = authenticate(request, nickname=data["nickname"], password=data["password"])
        if user is None:
            return Response({"detail": _("Nickname yoki parol noto'g'ri.")}, status=401)

        # From here on the user is known — honor their stored language
        # preference over whatever Accept-Language said, for the rest of
        # this request's messages (spec §19: uz/ru/en).
        translation.activate(user.preferred_language)

        if not user.is_active:
            return Response({"detail": _("Akkount faol emas (ban qilingan bo'lishi mumkin).")}, status=403)

        if user.has_confirmed_2fa_device:
            otp_token = data.get("otp_token")
            if not otp_token:
                return Response({"detail": _("2FA kod talab qilinadi."), "requires_otp": True}, status=401)
            device = TOTPDevice.objects.filter(user=user, confirmed=True).first()
            if not device or not device.verify_token(otp_token):
                return Response({"detail": _("2FA kod noto'g'ri.")}, status=401)

        return Response(_issue_token_payload(user), status=200)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class ProfileEditView(generics.GenericAPIView):
    """PATCH /auth/me/profile-edit/ — the one self-service nickname/avatar
    edit, limited to once every 30 days (spec: "1 oyda 1 marta o'zgartira
    olsin"). Deliberately separate from MeView (which handles the other,
    unlimited profile fields like country/preferred_language)."""

    serializer_class = ProfileEditSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def patch(self, request, *args, **kwargs):
        user = request.user
        if user.last_profile_edit_at:
            elapsed = timezone.now() - user.last_profile_edit_at
            if elapsed < timedelta(days=PROFILE_EDIT_COOLDOWN_DAYS):
                remaining_days = PROFILE_EDIT_COOLDOWN_DAYS - elapsed.days
                return Response(
                    {"detail": _("Profilni faqat 30 kunda bir marta o'zgartirish mumkin. Yana %(days)s kun qoldi.") % {"days": remaining_days}},
                    status=429,
                )

        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)

        if "nickname" in serializer.validated_data:
            user.nickname = serializer.validated_data["nickname"]
        if "avatar" in serializer.validated_data:
            user.avatar = serializer.validated_data["avatar"]
        user.last_profile_edit_at = timezone.now()
        user.save(update_fields=["nickname", "avatar", "last_profile_edit_at"])

        return Response(UserProfileSerializer(user, context={"request": request}).data)


class PublicProfileView(generics.RetrieveAPIView):
    serializer_class = PublicUserProfileSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = "nickname"
    lookup_url_kwarg = "nickname"
    queryset = User.objects.all()

    def get_object(self):
        nickname = self.kwargs["nickname"]
        return generics.get_object_or_404(User, nickname__iexact=nickname)


class TwoFactorSetupView(APIView):
    """Bosqich 2: enroll a TOTP device. Enforcement (requires_2fa flag) is
    structural for now per spec — premium/high-ELO accounts are expected to
    enroll, but login only *requires* OTP once a device is confirmed."""

    serializer_class = TwoFactorSetupResponseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        TOTPDevice.objects.filter(user=request.user, confirmed=False).delete()
        device = TOTPDevice.objects.create(user=request.user, name="syvantra-totp", confirmed=False)
        secret = base64.b32encode(device.bin_key).decode("utf-8").replace("=", "")
        label = urllib.parse.quote(f"Syvantra:{request.user.email}")
        provisioning_uri = f"otpauth://totp/{label}?secret={secret}&issuer=Syvantra"
        return Response({"secret": secret, "provisioning_uri": provisioning_uri})


class TwoFactorConfirmView(APIView):
    serializer_class = TwoFactorConfirmSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        token = request.data.get("token")
        device = TOTPDevice.objects.filter(user=request.user, confirmed=False).order_by("-id").first()
        if not device:
            return Response({"detail": "Avval /auth/2fa/setup/ chaqiring."}, status=400)
        if not token or not device.verify_token(token):
            return Response({"detail": "Token noto'g'ri."}, status=400)
        device.confirmed = True
        device.save(update_fields=["confirmed"])
        return Response({"detail": "2FA muvaffaqiyatli yoqildi."})
