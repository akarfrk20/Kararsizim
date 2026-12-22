from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models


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

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def save(self, *args, **kwargs):
        self.email = self.email.lower()
        self.username = self.username.lower()
        super().save(*args, **kwargs)
