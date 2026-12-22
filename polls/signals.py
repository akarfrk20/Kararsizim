from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from . import services


@receiver(user_logged_in)
def transfer_guest_votes(sender, request, user, **kwargs):
    voter_key = services.get_voter_key(request) if request else ""
    if voter_key:
        services.transfer_votes(voter_key, user)
