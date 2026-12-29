"""Kötüye kullanım sınırları.

Sayaçlar veritabanındadır, çünkü Vercel'de bellek kopyalar arasında paylaşılmaz.
IP adresi ve e-posta kaydedilmez; yalnızca SECRET_KEY ile üretilmiş özetleri tutulur.
"""

import ipaddress
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import RateLimit

# Ad: (en fazla deneme, süre). Okul ve mobil ağlarda birçok kişi aynı IP'yi paylaşır.
LIMITS = {
    "login_account": (5, timedelta(minutes=15)),  # aynı ağdan aynı hesaba
    "login_ip": (50, timedelta(minutes=15)),
    "signup": (10, timedelta(hours=1)),
    "guest_vote": (30, timedelta(hours=1)),  # anket başına
    "guest_report": (10, timedelta(hours=1)),
}


def client_network(request):
    """İsteğin geldiği ağ. IPv6'da bir kişi /64'ün tamamını kullanabilir."""
    header = request.META.get(settings.CLIENT_IP_HEADER) or request.META.get("REMOTE_ADDR", "")
    try:
        address = ipaddress.ip_address(header.split(",")[0].strip())
    except ValueError:
        return "unknown"
    if address.version == 6:
        if address.ipv4_mapped:
            return str(address.ipv4_mapped)
        return str(ipaddress.ip_network((address, 64), strict=False))
    return str(address)


def _key(name, parts):
    return salted_hmac(f"ratelimit.{name}", "\n".join(map(str, parts)), algorithm="sha256").hexdigest()


def hit(name, *parts):
    """Bir deneme sayar. Sınır dolduysa saymaz ve False döner."""
    limit, period = LIMITS[name]
    now = timezone.now()
    with transaction.atomic():
        # Satır kilitlenir: aynı anda gelen istekler sınırı aşamaz.
        row, created = RateLimit.objects.select_for_update().get_or_create(
            key=_key(name, parts), defaults={"expires_at": now + period}
        )
        if row.expires_at <= now:
            row.count, row.expires_at = 0, now + period
        allowed = row.count < limit
        if allowed:
            row.count += 1
            row.save()
    if created:
        RateLimit.objects.filter(expires_at__lte=now).delete()
    return allowed


def release(name, *parts):
    """Sayılmaması gereken denemeyi geri alır."""
    RateLimit.objects.filter(key=_key(name, parts), count__gt=0).update(count=F("count") - 1)


def reset(name, *parts):
    RateLimit.objects.filter(key=_key(name, parts)).delete()
