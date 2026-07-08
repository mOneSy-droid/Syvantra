import base64
import urllib.parse

from django.core.management.base import BaseCommand, CommandError
from django_otp.plugins.otp_totp.models import TOTPDevice


class Command(BaseCommand):
    """Bootstraps a confirmed TOTP device for a staff user.

    Spec §9 requires 2FA to be mandatory for admin login (enforced via
    OTPAdminSite, see apps.moderation.apps.ModerationConfig.ready). Without
    at least one confirmed device, a user can never satisfy
    OTPAdminSite.has_permission() and would be locked out of /control-panel/
    entirely — this command exists specifically to provision that first
    device out-of-band, before the user ever needs to log in.
    """

    help = "Create a confirmed TOTP device for a staff user (bootstraps admin 2FA)."

    def add_arguments(self, parser):
        parser.add_argument("email", help="Email of the staff/superuser to enroll.")

    def handle(self, *args, **options):
        from apps.accounts.models import User

        try:
            user = User.objects.get(email=options["email"])
        except User.DoesNotExist as exc:
            raise CommandError(f"No user found with email {options['email']!r}") from exc

        if not user.is_staff:
            self.stdout.write(self.style.WARNING(
                "This user is not is_staff — they still won't be able to log into /control-panel/ "
                "regardless of 2FA. Set is_staff=True first (e.g. via createsuperuser or the shell)."
            ))

        TOTPDevice.objects.filter(user=user, confirmed=False).delete()
        device = TOTPDevice.objects.create(user=user, name="admin-bootstrap", confirmed=True)

        secret = base64.b32encode(device.bin_key).decode("utf-8").replace("=", "")
        label = urllib.parse.quote(f"Syvantra Admin:{user.email}")
        provisioning_uri = f"otpauth://totp/{label}?secret={secret}&issuer=Syvantra"

        self.stdout.write(self.style.SUCCESS(f"2FA device created and confirmed for {user.email}."))
        self.stdout.write("")
        self.stdout.write("Add this to Google Authenticator / Authy / 1Password, etc.:")
        self.stdout.write(f"  Secret key (manual entry): {secret}")
        self.stdout.write(f"  Provisioning URI:          {provisioning_uri}")
        self.stdout.write("")
        self.stdout.write("Then log into /control-panel/ with email+password+the 6-digit code from your app.")
