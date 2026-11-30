"""Which of the site's languages are switched on.

``settings.LANGUAGES`` lists the languages the site *can* show: the ones its
interface is translated into and its content can be stored in. Which of them
it *does* show is chosen in the admin (Site Configuration > Languages) and
stored in ``SiteConfiguration.extra_languages``. The default language
(English) is always on.

A language that's off has no pages (its addresses redirect to English; see
portfolio.middleware.EnabledLanguagesMiddleware), no flag in the navbar, no
hreflang links or sitemap entries, and its fields are hidden in the admin.
"""
from django.conf import settings


def default_language():
    return settings.LANGUAGE_CODE


def supported():
    """Every language the site can show, as (code, name) pairs."""
    return list(settings.LANGUAGES)


def optional():
    """The languages that can be switched on and off: all but the default."""
    return [(code, name) for code, name in settings.LANGUAGES if code != settings.LANGUAGE_CODE]


def enabled(config=None):
    """The languages switched on, as (code, name) pairs, default first."""
    if config is None:
        from home.models import SiteConfiguration
        config = SiteConfiguration.get_solo()
    chosen = set(config.extra_languages or [])
    return [(code, name) for code, name in settings.LANGUAGES
            if code == settings.LANGUAGE_CODE or code in chosen]


def enabled_codes(config=None):
    return [code for code, _name in enabled(config)]


def optional_enabled(config=None):
    """The codes of the languages switched on besides the default."""
    return [code for code in enabled_codes(config) if code != settings.LANGUAGE_CODE]
