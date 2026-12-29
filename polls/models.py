from django.conf import settings
from django.db import models
from django.db.models import Count, Prefetch, Q


class PollQuerySet(models.QuerySet):
    def visible(self):
        """Yöneticinin gizlemediği, sahibinin silmediği, herkese açık anketler."""
        return self.not_deleted().filter(is_hidden=False)

    def not_deleted(self):
        return self.filter(deleted_at=None)

    def for_cards(self):
        """Kart için gereken her şey; `services.prepare_cards` ile birlikte kullanılır."""
        options = Option.objects.annotate(vote_count=Count("votes"))
        return self.select_related("author").prefetch_related(Prefetch("options", options))


class Poll(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="polls"
    )
    question = models.CharField("soru", max_length=200)
    description = models.TextField("açıklama", max_length=500, blank=True)
    is_hidden = models.BooleanField("gizli", default=False)  # moderasyon
    # Bildirilmiş anketi sahibi silerse dolar; yönetici inceleyene kadar kayıt kalır.
    deleted_at = models.DateTimeField("sahibi sildi", null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    objects = PollQuerySet.as_manager()

    class Meta:
        verbose_name = "anket"
        verbose_name_plural = "anketler"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.question


class Option(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name="options")
    text = models.CharField("seçenek", max_length=80)
    position = models.PositiveSmallIntegerField()

    class Meta:
        verbose_name = "seçenek"
        verbose_name_plural = "seçenekler"
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["poll", "position"], name="unique_option_position"
            )
        ]

    def __str__(self):
        return self.text


class Vote(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name="votes")
    option = models.ForeignKey(Option, on_delete=models.CASCADE, related_name="votes")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="votes",
        null=True,
        blank=True,
    )
    voter_key = models.CharField(max_length=36, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["poll", "user"],
                condition=Q(user__isnull=False),
                name="one_vote_per_user",
            ),
            models.UniqueConstraint(
                fields=["poll", "voter_key"],
                condition=~Q(voter_key=""),
                name="one_vote_per_anonymous",
            ),
            # Oy ya bir üyeye ya da bir çerez kimliğine aittir, ikisine birden değil.
            models.CheckConstraint(
                condition=(
                    Q(user__isnull=False, voter_key="")
                    | (Q(user__isnull=True) & ~Q(voter_key=""))
                ),
                name="vote_has_one_owner",
            ),
        ]


class Report(models.Model):
    class Reason(models.TextChoices):
        SPAM = "spam", "Spam veya reklam"
        ABUSE = "abuse", "Hakaret, nefret veya zorbalık"
        SEXUAL = "sexual", "Cinsel içerik"
        VIOLENCE = "violence", "Şiddet veya kendine zarar verme"
        PRIVACY = "privacy", "Birinin kişisel bilgisi"
        OTHER = "other", "Başka bir sebep"

    poll = models.ForeignKey(
        Poll, on_delete=models.CASCADE, related_name="reports", verbose_name="anket"
    )
    reason = models.CharField("sebep", max_length=20, choices=Reason)
    note = models.TextField("not", max_length=300, blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reports",
        null=True,
        blank=True,
        verbose_name="bildiren",
    )
    voter_key = models.CharField(max_length=36, blank=True, default="")
    created_at = models.DateTimeField("tarih", auto_now_add=True)

    class Meta:
        verbose_name = "bildirim"
        verbose_name_plural = "bildirimler"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["poll", "user"],
                condition=Q(user__isnull=False),
                name="one_report_per_user",
            ),
            models.UniqueConstraint(
                fields=["poll", "voter_key"],
                condition=~Q(voter_key=""),
                name="one_report_per_anonymous",
            ),
        ]

    def __str__(self):
        return f"{self.get_reason_display()}: {self.poll}"
