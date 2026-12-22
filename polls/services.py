from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from .models import Option, Poll

DAILY_POLL_LIMIT = 10


class PollLimitReached(Exception):
    pass


@transaction.atomic
def create_poll(author, question, description, options):
    # Kullanıcı satırını kilitle: aynı anda gelen istekler sınırı aşamasın.
    get_user_model().objects.select_for_update().get(pk=author.pk)
    since = timezone.now() - timedelta(hours=24)
    if author.polls.filter(created_at__gt=since).count() >= DAILY_POLL_LIMIT:
        raise PollLimitReached
    poll = Poll.objects.create(author=author, question=question, description=description)
    Option.objects.bulk_create(
        Option(poll=poll, text=text, position=position)
        for position, text in enumerate(options, start=1)
    )
    return poll
