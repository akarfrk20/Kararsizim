from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from polls import services
from polls.models import Poll

# (kullanıcı adı, kaç saat önce, soru, açıklama, [(seçenek, oy sayısı)])
DEMO_POLLS = [
    (
        "ornek_deniz", 1, "Bugün sınavıma mı gitsem yoksa restorana mı gitsem?",
        "Sınav telafisi var ama hoca biraz sinirli.",
        [("Sınava git", 9), ("Restorana git", 5)],
    ),
    (
        "ornek_ece", 4, "Hafta sonu ne yapsam?", "",
        [
            ("Evde dizi izle", 6), ("Arkadaşlarla buluş", 8),
            ("Doğa yürüyüşüne çık", 4), ("Bütün gün uyu", 7),
        ],
    ),
    (
        "ornek_mert", 9, "Saçımı kestirsem mi, uzatmaya devam mı etsem?",
        "İki yıldır uzatıyorum, yaz geliyor.",
        [("Kestir gitsin", 3), ("Uzatmaya devam", 6), ("Sadece uçlarından aldır", 4)],
    ),
    (
        "ornek_ece", 26, "Kedi mi sahiplensem köpek mi?",
        "Küçük bir evde yaşıyorum ve gündüzleri işteyim.",
        [
            ("Kedi", 11), ("Köpek", 4), ("İkisi de", 2),
            ("Şimdilik hiçbiri", 5), ("Balıkla başla", 1),
        ],
    ),
    ("ornek_mert", 50, "Telefonumu yenilesem mi?", "", [("Yenile", 0), ("Bir yıl daha idare et", 0)]),
]


class Command(BaseCommand):
    help = "Örnek anketler ekler. Var olanlara dokunmaz. Yalnızca DEBUG=True iken çalışır."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo yalnızca DEBUG=True iken çalışır.")
        added = 0
        for username, hours, question, description, choices in DEMO_POLLS:
            author = self.get_author(username)
            if author.polls.filter(question=question).exists():
                continue
            poll = services.create_poll(author, question, description, [t for t, _ in choices])
            for option, (_, votes) in zip(poll.options.all(), choices, strict=True):
                for _ in range(votes):
                    services.cast_vote(option, voter_key=services.new_voter_key())
            created_at = timezone.now() - timedelta(hours=hours)
            Poll.objects.filter(pk=poll.pk).update(created_at=created_at)
            added += 1
        self.stdout.write(self.style.SUCCESS(f"{added} örnek anket eklendi."))

    def get_author(self, username):
        User = get_user_model()
        author = User.objects.filter(username=username).first()
        # Parola verilmez: örnek hesaplarla giriş yapılamaz.
        return author or User.objects.create_user(username, f"{username}@ornek.example")
