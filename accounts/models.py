from django.contrib.auth.models import AbstractUser, UserManager as BaseUserManager
from django.core.validators import RegexValidator
from django.db import models


class UserManager(BaseUserManager):
    def get_by_natural_key(self, username):
        # Girişte e-postanın büyük/küçük harfi fark etmesin (yönetim paneli dahil).
        return super().get_by_natural_key(username.lower())


class User(AbstractUser):
    email = models.EmailField("e-posta", unique=True)
    username = models.CharField(
        "kullanıcı adı",
        max_length=20,
        unique=True,
        validators=[
            RegexValidator(
                r"^[a-z0-9_]{3,20}\Z",
                "3-20 karakter; yalnızca küçük harf (a-z), rakam ve _ kullanabilirsin.",
            )
        ],
        error_messages={"unique": "Bu kullanıcı adı alınmış."},
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def save(self, *args, **kwargs):
        self.email = self.email.lower()
        self.username = self.username.lower()
        super().save(*args, **kwargs)


class RateLimit(models.Model):
    """Kısa süreli deneme sayacı; bkz. `ratelimit.py`."""

    key = models.CharField(max_length=64, unique=True)
    count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(db_index=True)
