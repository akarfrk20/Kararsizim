import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts import ratelimit

from .models import Option, Poll, Report, Vote

DAILY_POLL_LIMIT = 10

VOTER_COOKIE = "voter_id"
VOTER_COOKIE_AGE = 60 * 60 * 24 * 365


class PollLimitReached(Exception):
    pass


@transaction.atomic
def create_poll(author, question, description, options):
    # Kullanıcı satırını kilitle: aynı anda gelen istekler sınırı aşamasın.
    get_user_model().objects.select_for_update().get(pk=author.pk)
    since = timezone.now() - timedelta(hours=24)
    if author.polls.not_deleted().filter(created_at__gt=since).count() >= DAILY_POLL_LIMIT:
        raise PollLimitReached
    poll = Poll.objects.create(author=author, question=question, description=description)
    Option.objects.bulk_create(
        Option(poll=poll, text=text, position=position)
        for position, text in enumerate(options, start=1)
    )
    return poll


def get_voter_key(request):
    """Misafirin çerez kimliği. Çerez yoksa veya imzası bozuksa boş metin."""
    if hasattr(request, "voter_key"):  # Bu istekte yeni verildi, çerez henüz yok.
        return request.voter_key
    return request.get_signed_cookie(VOTER_COOKIE, default="", max_age=VOTER_COOKIE_AGE)


def set_voter_cookie(response, voter_key):
    response.set_signed_cookie(
        VOTER_COOKIE,
        voter_key,
        max_age=VOTER_COOKIE_AGE,
        httponly=True,
        samesite="Lax",
        secure=not settings.DEBUG,
    )


def new_voter_key():
    return str(uuid.uuid4())


def identify_voter(request):
    """İşlemi yapan kişi: üye ya da çerez kimliği. Çerezi olmayana yeni kimlik verir."""
    if request.user.is_authenticated:
        return {"user": request.user, "voter_key": ""}
    # İstekte saklanır; kart, çerez henüz tarayıcıya gitmeden doğru çizilsin.
    request.voter_key = get_voter_key(request) or new_voter_key()
    return {"user": None, "voter_key": request.voter_key}


def hit_guest_limit(request, voter, name, *parts):
    """Çerezini silip tekrar deneyen misafiri sınırlar. Üyelere uygulanmaz."""
    if voter["user"]:
        return True
    return ratelimit.hit(name, ratelimit.client_network(request), *parts)


def cast_vote(option, user=None, voter_key=""):
    """Oyu kaydeder. Kişi bu ankette zaten oy verdiyse False döner."""
    try:
        with transaction.atomic():
            Vote.objects.create(
                poll_id=option.poll_id, option=option, user=user, voter_key=voter_key
            )
    except IntegrityError:
        # Tek oy kuralını veritabanı kısıtı sağlar; çift tıklama buraya düşer.
        return False
    return True


def report_poll(poll, reason, note="", user=None, voter_key=""):
    """Bildirimi kaydeder. Kişi bu anketi zaten bildirdiyse False döner."""
    try:
        with transaction.atomic():
            Report.objects.create(
                poll=poll, reason=reason, note=note, user=user, voter_key=voter_key
            )
    except IntegrityError:
        return False
    return True


@transaction.atomic
def delete_poll(poll):
    """Anketi siler. Bildirilmişse yalnızca yönetici görür; kanıt kaybolmaz."""
    # Kilit, silme sırasında gelen bildirimi bekletir.
    poll = Poll.objects.select_for_update().get(pk=poll.pk)
    if poll.reports.exists():
        poll.deleted_at = timezone.now()
        poll.save(update_fields=["deleted_at"])
    else:
        poll.delete()


@transaction.atomic
def transfer_votes(voter_key, user):
    """Misafirken verilen oyları hesaba aktarır; çakışmada hesabın oyu kalır."""
    votes = Vote.objects.filter(voter_key=voter_key)
    votes.filter(poll__in=Vote.objects.filter(user=user).values("poll")).delete()
    votes.update(user=user, voter_key="")


def percentage(count, total):
    """Tam sayıya yuvarlar (yarım yukarı). Hiç oy yoksa 0."""
    return (200 * count + total) // (2 * total) if total else 0


def prepare_cards(polls, request):
    """`for_cards()` ile gelen anketlere, bakan kişiye göre kart bilgisini ekler.

    Yüzdeler yalnızca sonucu görebilecek kişi için hesaplanır; böylece şablon
    hatası bile sonuçları sızdıramaz.
    """
    user = request.user
    if user.is_authenticated:
        owner = {"user": user}
    else:
        # Boş kimlikle eşleşme olmaz: üyelerin oylarında da voter_key boştur.
        owner = {"voter_key": get_voter_key(request), "user": None}
    chosen = {}
    if user.is_authenticated or owner["voter_key"]:
        chosen = dict(
            Vote.objects.filter(poll__in=[poll.pk for poll in polls], **owner).values_list(
                "poll_id", "option_id"
            )
        )

    for poll in polls:
        poll.option_list = list(poll.options.all())
        poll.total_votes = sum(option.vote_count for option in poll.option_list)
        poll.chosen_option_id = chosen.get(poll.pk)
        poll.can_vote = poll.chosen_option_id is None and not poll.is_hidden
        poll.show_results = poll.chosen_option_id is not None or poll.author_id == user.pk
        if poll.show_results:
            for option in poll.option_list:
                option.percent = percentage(option.vote_count, poll.total_votes)
    return polls
