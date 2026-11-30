"""Helpers for tests."""
from django_otp import DEVICE_ID_SESSION_KEY
from django_otp.plugins.otp_totp.models import TOTPDevice


def login_to_admin(client, user):
    """Sign ``user`` in as the admin requires: a password session that has
    also passed the two-factor step (portfolio/two_factor.py)."""
    client.force_login(user)
    device = TOTPDevice.objects.create(user=user, name='Test', confirmed=True)
    session = client.session
    session[DEVICE_ID_SESSION_KEY] = device.persistent_id
    session.save()
    return device
