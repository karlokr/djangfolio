"""Two-factor sign-in for the admin, with django-otp.

Signing in to the admin takes a password and then a code from an
authenticator app (TOTP), or one of the account's single-use backup codes.
Until the second step, the admin treats the user as not signed in
(PortfolioAdminSite.has_permission checks ``user.is_verified()``).

The flow, on PortfolioAdminSite's own pages:

1. ``login/``: Django's password form. Afterwards, the admin sends the user
   on to step 2 (PortfolioAdminSite.login).
2. ``two-factor/``: enter a code. A user without an authenticator yet goes
   to ``two-factor/setup/`` instead: scan a QR code, confirm one code, and
   get ten backup codes, shown once.

Wrong codes are throttled per device by django-otp (1, 2, 4, 8... seconds),
and each is also reported as a failed login, so django-axes counts it with
wrong passwords and locks the address out after AXES_FAILURE_LIMIT.

Lost the phone and the backup codes? ``python manage.py addstatictoken
<username>`` prints a new single-use code.
"""
from base64 import b32encode
from io import BytesIO

from django import forms
from django.contrib import auth
from django.contrib.auth.signals import user_login_failed
from django.db import transaction
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST

import django_otp
from django_otp import devices_for_user, user_has_device
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice

BACKUP_CODE_COUNT = 10
# The authenticator being set up, until its first code confirms it.
SETUP_SESSION_KEY = 'two_factor_setup_device'


class CodeForm(forms.Form):
    code = forms.CharField(
        label='Code',
        max_length=20,
        widget=forms.TextInput(attrs={
            'autocomplete': 'one-time-code',
            'autofocus': True,
            'autocapitalize': 'none',
            'spellcheck': 'false',
        }),
    )

    def clean_code(self):
        # Apps show codes as "123 456"; backup codes are lowercase.
        return ''.join(self.cleaned_data['code'].split()).lower()


def is_verified(user):
    verified = getattr(user, 'is_verified', None)
    return bool(verified and verified())


def needs_second_step(request):
    """Signed in with a password, as admin staff, but no code yet."""
    user = request.user
    return user.is_authenticated and user.is_active and user.is_staff and not is_verified(user)


def _next_url(request, admin_site):
    url = request.POST.get('next') or request.GET.get('next')
    if url and url_has_allowed_host_and_scheme(url, {request.get_host()}, request.is_secure()):
        return url
    return reverse(f'{admin_site.name}:index')


def _with_next(url, request):
    nxt = request.POST.get('next') or request.GET.get('next')
    if nxt:
        from urllib.parse import urlencode
        url += '?' + urlencode({'next': nxt})
    return url


def _context(request, admin_site, **extra):
    context = {
        **admin_site.each_context(request),
        'title': 'Two-factor authentication',
        'next': request.POST.get('next') or request.GET.get('next') or '',
        'logout_url': reverse(f'{admin_site.name}:two_factor_cancel'),
    }
    context.update(extra)
    return context


def _report_failure(request):
    # Counted by django-axes with wrong passwords (same lockout).
    user_login_failed.send(
        sender=__name__,
        credentials={'username': request.user.get_username()},
        request=request,
    )


@never_cache
@csrf_protect
def verify(request, admin_site):
    """Step 2: a code from the authenticator app, or a backup code."""
    if not needs_second_step(request):
        if request.user.is_authenticated and is_verified(request.user):
            return redirect(_next_url(request, admin_site))
        return redirect(_with_next(reverse(f'{admin_site.name}:login'), request))
    if not user_has_device(request.user):
        return redirect(_with_next(reverse(f'{admin_site.name}:two_factor_setup'), request))

    form = CodeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        code = form.cleaned_data['code']
        device = None
        for candidate in devices_for_user(request.user):
            device = django_otp.verify_token(request.user, candidate.persistent_id, code)
            if device:
                break
        if device:
            django_otp.login(request, device)
            return redirect(_next_url(request, admin_site))
        _report_failure(request)
        form.add_error('code', "That code didn't work. Check your authenticator app and try again.")

    return TemplateResponse(request, 'admin/two_factor/verify.html', _context(
        request, admin_site, form=form,
        backup_codes_left=StaticToken.objects.filter(device__user=request.user, device__confirmed=True).count(),
    ))


@never_cache
@csrf_protect
def setup(request, admin_site):
    """First sign-in without an authenticator: add one, then show backup codes."""
    if not needs_second_step(request):
        if request.user.is_authenticated and is_verified(request.user):
            return redirect(_next_url(request, admin_site))
        return redirect(_with_next(reverse(f'{admin_site.name}:login'), request))
    if user_has_device(request.user):
        # Already set up: adding another authenticator needs a code from it.
        return redirect(_with_next(reverse(f'{admin_site.name}:two_factor'), request))

    device = None
    device_id = request.session.get(SETUP_SESSION_KEY)
    if device_id:
        device = TOTPDevice.objects.filter(pk=device_id, user=request.user, confirmed=False).first()
    if device is None:
        TOTPDevice.objects.filter(user=request.user, confirmed=False).delete()
        device = TOTPDevice.objects.create(user=request.user, name='Authenticator app', confirmed=False)
        request.session[SETUP_SESSION_KEY] = device.pk

    form = CodeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        if device.verify_token(form.cleaned_data['code']):
            with transaction.atomic():
                device.confirmed = True
                device.save()
                codes = _new_backup_codes(request.user)
            request.session.pop(SETUP_SESSION_KEY, None)
            django_otp.login(request, device)
            return TemplateResponse(request, 'admin/two_factor/backup_codes.html', _context(
                request, admin_site, codes=codes, continue_url=_next_url(request, admin_site),
            ))
        _report_failure(request)
        form.add_error('code', "That code didn't match. Codes change every 30 seconds; try the current one.")

    secret = b32encode(device.bin_key).decode().rstrip('=')
    return TemplateResponse(request, 'admin/two_factor/setup.html', _context(
        request, admin_site, form=form,
        qr_svg=_qr_svg(device.config_url),
        secret=' '.join(secret[i:i + 4] for i in range(0, len(secret), 4)),
    ))


@require_POST
@csrf_protect
def cancel(request, admin_site):
    """Sign out from the code step (a different account, or no phone to hand)."""
    auth.logout(request)
    return redirect(reverse(f'{admin_site.name}:login'))


def _new_backup_codes(user):
    """Replace the user's backup codes with a fresh set; return them."""
    StaticDevice.objects.filter(user=user).delete()
    device = StaticDevice.objects.create(user=user, name='Backup codes', confirmed=True)
    codes = [StaticToken.random_token() for _ in range(BACKUP_CODE_COUNT)]
    device.token_set.bulk_create([StaticToken(device=device, token=code) for code in codes])
    return codes


def _qr_svg(data):
    import segno
    out = BytesIO()
    # omitsize: a viewBox instead of a fixed width and height, so the CSS
    # size (theme.css) scales the whole code rather than cropping it, which
    # left phones unable to read it.
    segno.make(data, error='m').save(out, kind='svg', border=4, xmldecl=False, svgns=True,
                                     omitsize=True, dark='#111', light='#fff')
    return out.getvalue().decode()
