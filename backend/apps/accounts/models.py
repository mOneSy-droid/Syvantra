import secrets

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from apps.core.constants import trust_score_to_label, trust_score_to_queue_tier

from .managers import UserManager
from .validators import validate_nickname


class User(AbstractBaseUser, PermissionsMixin):
    """Custom user — deliberately not AbstractUser (no unused `username`
    baggage). email is the login identifier; nickname is the public handle.

    Anti-cheat-relevant fields live here because they gate core account
    behavior: hardware_id (device-level bans), trust_score (queue routing),
    review_queue (moderation escalation flag, see apps.trust signals).
    """

    email = models.EmailField(unique=True)
    nickname = models.CharField(max_length=20, unique=True, validators=[validate_nickname])

    elo_rating = models.PositiveIntegerField(default=1000)
    matches_played = models.PositiveIntegerField(default=0)
    win_streak = models.PositiveIntegerField(default=0)
    longest_win_streak = models.PositiveIntegerField(default=0)

    trust_score = models.IntegerField(
        default=100, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    review_queue = models.BooleanField(
        default=False, help_text="Set by apps.trust escalation signal or ML suspicion flag."
    )

    is_premium = models.BooleanField(default=False)
    hardware_id = models.CharField(max_length=128, null=True, blank=True, unique=True, db_index=True)
    steam_id = models.CharField(
        max_length=32, null=True, blank=True, unique=True, db_index=True,
        help_text=(
            "SteamID64, if linked. Not collected anywhere yet — there's no "
            "Steam OAuth in this build — so this is currently just a "
            "forward-compatible hook: apps.moderation.anticheat only issues "
            "a real engine-level RCON ban when this is set, otherwise it "
            "falls back to an app-level suspension (blocks login/matchmaking "
            "but can't stop a manual `connect ip:port` in the CS2 console)."
        ),
    )

    country = models.CharField(max_length=2, blank=True, default="")
    avatar_url = models.URLField(blank=True, default="")
    avatar = models.ImageField(
        upload_to="avatars/", blank=True,
        help_text="Self-service upload via PATCH /auth/me/profile-edit/ — takes priority over avatar_url when set.",
    )
    is_online = models.BooleanField(default=False)
    last_profile_edit_at = models.DateTimeField(
        null=True, blank=True,
        help_text="Stamped by ProfileEditView — gates the once-per-30-days nickname/avatar self-edit.",
    )

    class Language(models.TextChoices):
        UZBEK = "uz", "Uzbek"
        RUSSIAN = "ru", "Russian"
        ENGLISH = "en", "English"

    preferred_language = models.CharField(max_length=8, choices=Language.choices, default=Language.UZBEK)

    referral_code = models.CharField(max_length=16, unique=True, blank=True)

    date_joined = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    # nickname is the login identifier (not email) — per product decision,
    # players/admins log in with their nickname; email is still required
    # and unique (used for account recovery / notifications), just not
    # used to authenticate.
    USERNAME_FIELD = "nickname"
    REQUIRED_FIELDS = ["email"]

    class Meta:
        indexes = [
            models.Index(fields=["elo_rating"]),
            models.Index(fields=["trust_score"]),
        ]

    def __str__(self):
        return self.nickname

    def save(self, *args, **kwargs):
        if not self.referral_code:
            self.referral_code = secrets.token_hex(4)
        super().save(*args, **kwargs)

    # --- derived/computed properties (single source of truth kept in
    # apps.elo / apps.core.constants so accounts, trust, and moderation
    # never disagree on tier boundaries) ---

    @property
    def rank_name(self) -> str:
        from apps.elo.calculator import elo_to_rank

        return elo_to_rank(self.elo_rating)

    @property
    def level(self) -> int:
        from apps.elo.calculator import elo_to_level

        return elo_to_level(self.elo_rating)

    @property
    def trust_label(self) -> str:
        return trust_score_to_label(self.trust_score)

    @property
    def queue_tier(self) -> str:
        """trusted / normal / restricted / shadow / banned — used by
        matchmaking to route queue placement (spec §Bosqich 6)."""
        return trust_score_to_queue_tier(self.trust_score)

    @property
    def requires_2fa(self) -> bool:
        """Enrollment SHOULD be prompted/enforced for premium or high-ELO
        accounts (spec: "flag sifatida, to'liq logika keyinroq"). Actual
        login-time OTP requirement kicks in once a confirmed TOTP device
        exists — see apps.accounts.serializers.SyvantraTokenObtainPairSerializer.
        """
        return self.is_premium or self.elo_rating >= 1900

    @property
    def has_confirmed_2fa_device(self) -> bool:
        from django_otp.plugins.otp_totp.models import TOTPDevice

        return TOTPDevice.objects.filter(user=self, confirmed=True).exists()


class BannedNickname(models.Model):
    """Admin-managed nickname blacklist (spec §15.4: "Taqiqlangan so'zlar
    ro'yxatini boshqarish (qo'shish/o'chirish, real-time yangilanadi)").
    Previously a hardcoded Python set — moved to the DB so moderators can
    edit it without a code deploy. The word list itself is cached (see
    apps.accounts.validators) since it's read on every registration.
    """

    word = models.CharField(max_length=32, unique=True, help_text="Case-insensitive; stored lowercase.")
    added_by = models.ForeignKey(
        User, null=True, blank=True, related_name="banned_nicknames_added", on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["word"]

    def save(self, *args, **kwargs):
        self.word = self.word.lower().strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.word


class Referral(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        COMPLETED = "completed", "Completed"

    referrer = models.ForeignKey(User, related_name="referrals_made", on_delete=models.CASCADE)
    referred_user = models.OneToOneField(
        User, related_name="referred_by_record", on_delete=models.CASCADE
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.COMPLETED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.referrer.nickname} -> {self.referred_user.nickname}"
