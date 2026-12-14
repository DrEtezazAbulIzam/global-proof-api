"""Email in Arabic, English and Turkish. Without SMTP settings, emails go to the log."""
import logging
import smtplib
import ssl
from email.message import EmailMessage
from html import escape

from .config import settings

log = logging.getLogger("globalproof.mail")

T = {
    "verify": {
        "ar": ("تأكيد البريد الإلكتروني في Global-Proof", "مرحباً {name}،", "يُؤكَّد البريد الإلكتروني بالضغط على الزر أدناه. صلاحية الرابط 48 ساعة.", "تأكيد البريد الإلكتروني"),
        "en": ("Confirm your email for Global-Proof", "Hello {name},", "Press the button to confirm your email address. The link is valid for 48 hours.", "Confirm email"),
        "tr": ("Global-Proof e-posta adresinizi doğrulayın", "Merhaba {name},", "E-posta adresinizi doğrulamak için düğmeye basın. Bağlantı 48 saat geçerlidir.", "E-postayı doğrula"),
    },
    "reset": {
        "ar": ("إعادة تعيين كلمة المرور في Global-Proof", "مرحباً {name}،", "وصل طلب لإعادة تعيين كلمة المرور. صلاحية الرابط ساعة واحدة. وإذا لم يكن الطلب من صاحب الحساب، فيمكن تجاهل هذه الرسالة.", "تعيين كلمة مرور جديدة"),
        "en": ("Reset your Global-Proof password", "Hello {name},", "You asked to reset your password. The link is valid for one hour. If this was not you, ignore this email.", "Set a new password"),
        "tr": ("Global-Proof şifrenizi sıfırlayın", "Merhaba {name},", "Şifrenizi sıfırlamak istediniz. Bağlantı bir saat geçerlidir. Bu isteği siz yapmadıysanız bu e-postayı yok sayın.", "Yeni şifre belirle"),
    },
    "rejected": {
        "ar": ("طلب الحساب في Global-Proof", "مرحباً {name}،", "نعتذر، لم توافق الإدارة على طلب فتح الحساب. وللاستفسار يمكن التواصل مع الدعم.", "التواصل مع الدعم"),
        "en": ("Your Global-Proof account request", "Hello {name},", "We are sorry, the administration did not approve your account request. For questions, please contact support.", "Contact support"),
        "tr": ("Global-Proof hesap talebiniz", "Merhaba {name},", "Üzgünüz, yönetim hesap talebinizi onaylamadı. Sorularınız için destekle iletişime geçebilirsiniz.", "Destekle iletişim"),
    },
    "invite": {
        "ar": ("دعوة إلى Global-Proof", "مرحباً {name}،", "أنشأت الإدارة حساباً لك في Global-Proof بهذا البريد الإلكتروني. اضغط الزر لاختيار كلمة المرور، والرابط صالح 72 ساعة.", "اختيار كلمة المرور"),
        "en": ("Your invitation to Global-Proof", "Hello {name},", "The administration has created a Global-Proof account for you with this email address. Press the button to choose your password; the link is valid for 72 hours.", "Choose a password"),
        "tr": ("Global-Proof davetiniz", "Merhaba {name},", "Yönetim bu e-posta adresiyle sizin için bir Global-Proof hesabı oluşturdu. Şifrenizi belirlemek için düğmeye basın; bağlantı 72 saat geçerlidir.", "Şifre belirle"),
    },
    "created": {
        "ar": ("حساب جديد في Global-Proof", "مرحباً {name}،", "أنشأت الإدارة حساباً لك في Global-Proof بهذا البريد الإلكتروني. كلمة المرور تصلك من الإدارة مباشرةً، ويمكن تغييرها في أي وقت من «نسيت كلمة المرور».", "تسجيل الدخول"),
        "en": ("Your new Global-Proof account", "Hello {name},", "The administration has created a Global-Proof account for you with this email address. You will receive the password from the administration directly; you can change it any time with “Forgot password”.", "Sign in"),
        "tr": ("Yeni Global-Proof hesabınız", "Merhaba {name},", "Yönetim bu e-posta adresiyle sizin için bir Global-Proof hesabı oluşturdu. Şifreniz size yönetim tarafından doğrudan iletilecek; istediğiniz zaman “Şifremi unuttum” ile değiştirebilirsiniz.", "Giriş yap"),
    },
    "approved": {
        "ar": ("تفعيل الحساب في Global-Proof", "مرحباً {name}،", "وافقت الإدارة على الحساب، ويمكن الآن تسجيل الدخول واستخدام Global-Proof.", "تسجيل الدخول"),
        "en": ("Your Global-Proof account is active", "Hello {name},", "The administration has approved your account. You can now sign in and use Global-Proof.", "Sign in"),
        "tr": ("Global-Proof hesabınız etkinleştirildi", "Merhaba {name},", "Yönetim hesabınızı onayladı. Artık giriş yapıp Global-Proof'u kullanabilirsiniz.", "Giriş yap"),
    },
}


def brand(html: str) -> str:
    """Keep the product name whole and left to right inside Arabic text."""
    return html.replace("Global-Proof", '<bdi style="white-space:nowrap">Global-Proof</bdi>')


def render(kind: str, lang: str, name: str, link: str) -> tuple[str, str, str]:
    lang = lang if lang in ("ar", "en", "tr") else "en"
    subject, hello, body, button = T[kind][lang]
    hello = hello.format(name=name or "")
    d = "rtl" if lang == "ar" else "ltr"
    html = f"""<!doctype html><html dir="{d}"><head><meta charset="utf-8"><link rel="stylesheet" href="{escape(settings.public_url)}/app/fonts/fonts.css"></head><body style="margin:0;background:#F3EDF8;font-family:Tajawal,Tahoma,Arial,sans-serif">
<table width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:28px 12px">
<table width="520" cellpadding="0" cellspacing="0" style="background:#fff;border-radius:16px;overflow:hidden">
<tr><td style="background:#311B42;color:#fff;padding:16px 24px;font-size:20px;font-weight:bold" dir="ltr">
<img src="{escape(settings.public_url)}/app/icon-192.png" width="36" height="36" alt="" style="vertical-align:middle;border-radius:8px;margin-right:10px">
<span style="vertical-align:middle">Global-Proof</span></td></tr>
<tr><td style="padding:24px;color:#14112B;font-size:15px;line-height:1.7" dir="{d}">
<p style="margin:0 0 8px">{escape(hello)}</p><p style="margin:0 0 20px">{brand(escape(body))}</p>
<a href="{escape(link)}" style="display:inline-block;background:#E4F23A;color:#14112B;text-decoration:none;font-weight:bold;padding:12px 22px;border-radius:999px">{escape(button)}</a>
<p style="margin:20px 0 0;font-size:12px;color:#5E5368;word-break:break-all" dir="ltr">{escape(link)}</p>
</td></tr>
<tr><td style="padding:14px 24px;background:#F7F4FA;color:#8A8195;font-size:11px" dir="ltr">Global-Proof · {escape(settings.public_url.replace("https://", ""))} · © MedTechLE</td></tr>
</table></td></tr></table></body></html>"""
    text = f"{hello}\n\n{body}\n\n{link}\n"
    return subject, text, html


def send(to: str, subject: str, text: str, html: str | None = None) -> None:
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = settings.smtp_from, to, subject
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    if not settings.smtp_host:
        log.warning("SMTP not configured; email to %s: %s\n%s", to, subject, text)
        return
    try:
        if settings.smtp_tls == "ssl":
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, context=ssl.create_default_context(), timeout=20) as s:
                if settings.smtp_user:
                    s.login(settings.smtp_user, settings.smtp_password)
                s.send_message(msg)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as s:
                if settings.smtp_tls == "starttls":
                    s.starttls(context=ssl.create_default_context())
                if settings.smtp_user:
                    s.login(settings.smtp_user, settings.smtp_password)
                s.send_message(msg)
    except Exception:  # never fail the request because of email delivery
        log.exception("email to %s failed", to)


# tests read this list instead of a real mailbox
outbox: list[dict] = []


def send_template(kind: str, to: str, lang: str, name: str, link: str) -> None:
    subject, text, html = render(kind, lang, name, link)
    outbox.append({"to": to, "kind": kind, "link": link, "subject": subject})
    del outbox[:-50]
    send(to, subject, text, html)
