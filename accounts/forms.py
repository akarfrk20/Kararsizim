from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm, UsernameField

from .models import User

RESERVED_WORDS = ("admin", "yonetici", "moderator", "destek", "kararsizim")
LOOKALIKES = str.maketrans("01345", "oieas", "_")


def looks_official(username):
    """`admin_1`, `4dmin`, `kararsizim_destek` gibi yetkili sanılacak adlar.

    Yalnızca başa ve sona bakılır; `badminton` gibi adlar serbesttir.
    """
    name = username.translate(LOOKALIKES)
    return name.startswith(RESERVED_WORDS) or name.endswith(RESERVED_WORDS)


REQUIRED_MESSAGE = "Bu alanı doldurmalısın."
INVALID_EMAIL_MESSAGE = "Geçerli bir e-posta adresi yazmalısın."


class LowercaseUsernameField(UsernameField):
    # Model doğrulayıcısı yalnızca küçük harf kabul eder; önce küçültülmeli.
    def to_python(self, value):
        return super().to_python(value).lower()


class SignupForm(BaseUserCreationForm):
    error_messages = {"password_mismatch": "Parolalar birbiriyle aynı değil."}

    class Meta:
        model = User
        fields = ["email", "username"]
        field_classes = {"username": LowercaseUsernameField}
        labels = {"email": "E-posta", "username": "Kullanıcı adı"}
        help_texts = {
            "email": "Kimseye gösterilmez, yalnızca giriş için.",
            "username": "Herkes bunu görür. 3-20 karakter; harf (a-z), rakam ve _.",
        }
        error_messages = {
            "email": {
                "unique": "Bu e-posta ile açılmış bir hesap var.",
                "invalid": INVALID_EMAIL_MESSAGE,
            },
        }
        widgets = {"email": forms.EmailInput(attrs={"autocomplete": "email"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, label_suffix="", **kwargs)
        self.fields["password1"].label = "Parola"
        self.fields["password1"].help_text = (
            "En az 8 karakter. Yalnızca rakamdan oluşmasın, kolay tahmin edilmesin."
        )
        self.fields["password2"].label = "Parola (tekrar)"
        self.fields["password2"].help_text = ""
        for field in self.fields.values():
            field.error_messages["required"] = REQUIRED_MESSAGE

    def clean(self):
        # Görünmez tuzak alan (_form.html) doluysa gönderen büyük ihtimalle bottur.
        if self.data.get("website"):
            raise forms.ValidationError("Kaydın tamamlanamadı. Formu yeniden doldurup dene.")
        return super().clean()

    def clean_email(self):
        return self.cleaned_data["email"].lower()

    def clean_username(self):
        username = self.cleaned_data["username"]
        if looks_official(username):
            raise forms.ValidationError("Bu kullanıcı adı kullanılamaz.")
        return username


class LoginLimitMixin:
    def get_invalid_login_error(self):
        if getattr(self.request, "login_limited", False):
            return forms.ValidationError("Çok fazla deneme yapıldı. 15 dakika sonra tekrar dene.")
        return super().get_invalid_login_error()


class AdminLoginForm(LoginLimitMixin, AdminAuthenticationForm):
    pass


class LoginForm(LoginLimitMixin, AuthenticationForm):
    username = forms.EmailField(
        label="E-posta",
        widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}),
        error_messages={"required": REQUIRED_MESSAGE, "invalid": INVALID_EMAIL_MESSAGE},
    )

    error_messages = {
        "invalid_login": "E-posta veya parola hatalı.",
        "inactive": "Bu hesap kapatılmış.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, label_suffix="", **kwargs)
        self.fields["password"].error_messages["required"] = REQUIRED_MESSAGE
