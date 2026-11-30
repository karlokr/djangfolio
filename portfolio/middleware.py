"""Site-wide middleware."""
import secrets

from urllib.parse import urlsplit

from django.conf import settings
from django.http import HttpResponsePermanentRedirect, HttpResponseRedirect
from django.urls import translate_url
from django.utils.translation import get_language_from_path
from django.utils.cache import add_never_cache_headers


class CanonicalHostMiddleware:
    """Redirect every other host the site answers on to SITE_URL's host.

    With SITE_URL set (for example https://example.com), a request for
    www.example.com/blog/ gets a permanent redirect to
    https://example.com/blog/, so search engines see one copy of each page
    instead of one per host. Does nothing when SITE_URL is unset.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        site = urlsplit(settings.SITE_URL) if settings.SITE_URL else None
        self.host = site.netloc.lower() if site else ''
        self.origin = f'{site.scheme}://{site.netloc}' if site else ''

    def __call__(self, request):
        if self.host and request.get_host().lower() != self.host:
            return HttpResponsePermanentRedirect(self.origin + request.get_full_path())
        return self.get_response(request)


class EnabledLanguagesMiddleware:
    """Send pages in a language that's switched off to their English address.

    settings.LANGUAGES lists every language the site can show, and the URL
    patterns answer for all of them (/hr/blog/). Which ones are on is chosen
    in the admin (home/languages.py); a request for one that's off gets a
    temporary redirect to the same page in English, so old links keep working
    and the language can be switched back on later. Runs after
    LocaleMiddleware.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        language = get_language_from_path(request.path_info)
        if language and language != settings.LANGUAGE_CODE:
            from home import languages
            from home.models import site_config_for
            if language not in languages.enabled_codes(site_config_for(request)):
                return HttpResponseRedirect(translate_url(request.get_full_path(), settings.LANGUAGE_CODE))
        return self.get_response(request)


class NeverCacheNotFoundMiddleware:
    """Mark 404 responses as never cacheable.

    During a deploy, a page from the new container can ask for a static file
    (``style.<new hash>.css``) that the old container, still answering some
    requests, doesn't have. Cloudflare cached that 404 and told browsers to
    keep it for 4 hours, so the site stayed unstyled after the deploy
    finished. Uncacheable, a 404 only affects the one request.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if response.status_code == 404:
            add_never_cache_headers(response)
        return response


class ContentSecurityPolicyMiddleware:
    """Send a Content-Security-Policy header with a per-request script nonce.

    Each request gets a fresh random nonce, available to templates as
    ``{{ request.csp_nonce }}``. Inline ``<script>`` tags must carry it
    (``<script nonce="{{ request.csp_nonce }}">``) to run; any script injected
    into the page without it is blocked. The policy itself lives in
    ``settings.CONTENT_SECURITY_POLICY``.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.csp_nonce = secrets.token_urlsafe(16)
        response = self.get_response(request)

        header = (
            'Content-Security-Policy-Report-Only'
            if getattr(settings, 'CSP_REPORT_ONLY', False)
            else 'Content-Security-Policy'
        )
        if header not in response:
            response[header] = self.build_policy(request.csp_nonce)
        return response

    @staticmethod
    def build_policy(nonce):
        directives = []
        for name, sources in settings.CONTENT_SECURITY_POLICY.items():
            values = ' '.join(source.format(nonce=nonce) for source in sources)
            directives.append(f'{name} {values}'.strip())
        return '; '.join(directives)
