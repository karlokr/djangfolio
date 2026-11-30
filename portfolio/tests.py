"""Two-factor sign-in for the admin (portfolio/two_factor.py)."""
import time
from base64 import b32encode

from axes.models import AccessAttempt, AccessFailureLog
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django_otp.oath import TOTP
from django_otp.plugins.otp_static.models import StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice

from portfolio.testing import login_to_admin

ADMIN = '/' + settings.ADMIN_URL


def current_code(device):
    totp = TOTP(device.bin_key, device.step, device.t0, device.digits, device.drift)
    totp.time = time.time()
    return f'{totp.token():06d}'


class TwoFactorTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser('admin', 'admin@example.com', 'correct horse')

    def sign_in(self):
        return self.client.post(f'{ADMIN}login/', {
            'username': 'admin', 'password': 'correct horse', 'next': ADMIN,
        })

    def test_password_alone_is_not_enough(self):
        response = self.sign_in()
        self.assertEqual(response.status_code, 302)
        # The admin still treats the session as signed out...
        response = self.client.get(ADMIN)
        self.assertRedirects(response, f'{ADMIN}login/?next={ADMIN}', fetch_redirect_response=False)
        # ...and its login page sends it on to the code step.
        response = self.client.get(f'{ADMIN}login/?next={ADMIN}')
        self.assertRedirects(response, f'{ADMIN}two-factor/?next={ADMIN}', fetch_redirect_response=False)
        # The markdown preview is staff-only, which now includes the code.
        self.assertEqual(self.client.post('/markdownx/markdownify/', {'content': 'x'}).status_code, 403)

    def test_first_sign_in_sets_up_an_authenticator(self):
        self.sign_in()
        response = self.client.get(f'{ADMIN}two-factor/')
        self.assertRedirects(response, f'{ADMIN}two-factor/setup/', fetch_redirect_response=False)

        page = self.client.get(f'{ADMIN}two-factor/setup/')
        # The whole QR code scales to the box (a viewBox, no fixed size).
        self.assertRegex(page.content.decode(), r'<svg[^>]*viewBox="0 0 (\d+) \1"')
        self.assertNotRegex(page.content.decode(), r'<svg[^>]*\swidth="')
        device = TOTPDevice.objects.get(user=self.user, confirmed=False)
        self.assertContains(page, b32encode(device.bin_key).decode()[:4])
        # Reloading keeps the same secret (the app may already have it).
        self.client.get(f'{ADMIN}two-factor/setup/')
        self.assertEqual(TOTPDevice.objects.get(user=self.user).pk, device.pk)

        response = self.client.post(f'{ADMIN}two-factor/setup/', {'code': '000000'})
        self.assertContains(response, "didn&#x27;t match")

        device.refresh_from_db()
        device.throttling_failure_count = 0
        device.save()
        response = self.client.post(f'{ADMIN}two-factor/setup/', {'code': current_code(device)})
        self.assertContains(response, 'Save your backup codes')
        codes = response.context['codes']
        self.assertEqual(len(codes), 10)
        self.assertTrue(TOTPDevice.objects.get(pk=device.pk).confirmed)
        self.assertEqual(self.client.get(ADMIN).status_code, 200)

    def test_code_step_with_app_or_backup_code(self):
        device = TOTPDevice.objects.create(user=self.user, name='Phone', confirmed=True)
        self.sign_in()
        response = self.client.post(f'{ADMIN}two-factor/', {'code': current_code(device), 'next': ADMIN})
        self.assertRedirects(response, ADMIN, fetch_redirect_response=False)
        self.assertEqual(self.client.get(ADMIN).status_code, 200)

        # A new session, with a backup code (each works once).
        self.client.logout()
        static = self.user.staticdevice_set.create(name='Backup codes', confirmed=True)
        StaticToken.objects.create(device=static, token='abcd2345')
        self.sign_in()
        response = self.client.post(f'{ADMIN}two-factor/', {'code': 'ABCD 2345'})
        self.assertRedirects(response, ADMIN, fetch_redirect_response=False)
        self.assertFalse(StaticToken.objects.filter(token='abcd2345').exists())

    def test_wrong_codes_count_as_failed_logins(self):
        TOTPDevice.objects.create(user=self.user, name='Phone', confirmed=True)
        self.sign_in()
        response = self.client.post(f'{ADMIN}two-factor/', {'code': '000000'})
        self.assertContains(response, "didn&#x27;t work")
        self.assertEqual(AccessAttempt.objects.get().failures_since_start, 1)
        self.assertEqual(AccessFailureLog.objects.count(), 1)
        self.assertEqual(self.client.get(ADMIN).status_code, 302)

    def test_failed_passwords_are_logged(self):
        self.client.post(f'{ADMIN}login/', {'username': 'admin', 'password': 'wrong'})
        self.assertEqual(AccessFailureLog.objects.get().username, 'admin')

    def test_sign_out_from_the_code_step(self):
        TOTPDevice.objects.create(user=self.user, name='Phone', confirmed=True)
        self.sign_in()
        response = self.client.post(f'{ADMIN}two-factor/sign-out/')
        self.assertRedirects(response, f'{ADMIN}login/', fetch_redirect_response=False)
        response = self.client.get(f'{ADMIN}two-factor/')
        self.assertRedirects(response, f'{ADMIN}login/', fetch_redirect_response=False)

    def test_helper_signs_in_fully(self):
        login_to_admin(self.client, self.user)
        self.assertEqual(self.client.get(ADMIN).status_code, 200)
