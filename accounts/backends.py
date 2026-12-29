from django.contrib.auth.backends import ModelBackend
from django.core.exceptions import PermissionDenied

from . import ratelimit


class RateLimitedBackend(ModelBackend):
    """Site ve yönetim paneli girişlerinde yanlış parola denemelerini sınırlar."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if request is None or not username or password is None:
            return super().authenticate(request, username, password, **kwargs)

        network = ratelimit.client_network(request)
        account = (network, username.lower())
        # Paroladan önce sayılır; aynı anda gönderilen denemeler de sınıra takılır.
        if not ratelimit.hit("login_account", *account) or not ratelimit.hit("login_ip", network):
            request.login_limited = True
            raise PermissionDenied
        user = super().authenticate(request, username, password, **kwargs)
        if user is not None:
            ratelimit.reset("login_account", *account)
            ratelimit.release("login_ip", network)
        return user
