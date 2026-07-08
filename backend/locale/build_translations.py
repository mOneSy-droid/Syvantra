"""
Regenerates locale/{ru,en}/LC_MESSAGES/django.{po,mo} from the dict below.

Why this exists instead of `manage.py makemessages`/`compilemessages`: those
need the GNU gettext binaries (xgettext/msgfmt), which aren't installed in
this dev environment. `polib` (pip-installable, pure Python) reads/writes
both .po and .mo directly, so translations stay real and reproducible
without that system dependency. Add new msgid/translation pairs here as
more strings get wrapped in gettext_lazy across the codebase, then run:

    python locale/build_translations.py
"""
import polib

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

TRANSLATIONS = {
    "ru": {
        "Bu email allaqachon ro'yxatdan o'tgan.": "Этот email уже зарегистрирован.",
        "Bu nickname band.": "Этот никнейм уже занят.",
        "Captcha tekshiruvidan o'tmadi.": "Проверка капчи не пройдена.",
        "Nickname yoki parol noto'g'ri.": "Неверный никнейм или пароль.",
        "Akkount faol emas (ban qilingan bo'lishi mumkin).": "Аккаунт неактивен (возможно, забанен).",
        "2FA kod talab qilinadi.": "Требуется код двухфакторной аутентификации.",
        "2FA kod noto'g'ri.": "Неверный код 2FA.",
        "Klan ochish uchun Premium obuna talab qilinadi.": "Для создания клана требуется Premium-подписка.",
    },
    "en": {
        "Bu email allaqachon ro'yxatdan o'tgan.": "This email is already registered.",
        "Bu nickname band.": "This nickname is already taken.",
        "Captcha tekshiruvidan o'tmadi.": "Captcha verification failed.",
        "Nickname yoki parol noto'g'ri.": "Incorrect nickname or password.",
        "Akkount faol emas (ban qilingan bo'lishi mumkin).": "Account is inactive (it may be banned).",
        "2FA kod talab qilinadi.": "A 2FA code is required.",
        "2FA kod noto'g'ri.": "Incorrect 2FA code.",
        "Klan ochish uchun Premium obuna talab qilinadi.": "A Premium subscription is required to create a clan.",
    },
}


def main():
    for lang, entries in TRANSLATIONS.items():
        po = polib.POFile()
        po.metadata = {
            "Project-Id-Version": "Syvantra",
            "Language": lang,
            "MIME-Version": "1.0",
            "Content-Type": "text/plain; charset=UTF-8",
            "Content-Transfer-Encoding": "8bit",
        }
        for msgid, msgstr in entries.items():
            po.append(polib.POEntry(msgid=msgid, msgstr=msgstr))

        lc_messages_dir = BASE_DIR / "locale" / lang / "LC_MESSAGES"
        lc_messages_dir.mkdir(parents=True, exist_ok=True)
        po.save(str(lc_messages_dir / "django.po"))
        po.save_as_mofile(str(lc_messages_dir / "django.mo"))
        print(f"wrote locale/{lang}/LC_MESSAGES/django.{{po,mo}} ({len(entries)} entries)")


if __name__ == "__main__":
    main()
