"""
Context processors for the home app.
Makes site configuration available to all templates.
"""
from django.conf import settings
from django.urls import translate_url
from django.utils.translation import get_language
from . import languages as site_languages
from .models import site_config_for
from .seo import site_root as get_site_root


def site_config(request):
    """
    Add site configuration to the context of all templates.
    This makes site_config available globally without needing to pass it in every view.
    
    Args:
        request: HttpRequest object (required by Django context processor interface)
    
    Returns:
        dict: Context dictionary with site_config and canonical_url
    """
    site_root = get_site_root(request)
    # The canonical address keeps only the page number of a paginated list;
    # any other query (filters, tracking parameters) points to the plain page.
    canonical_url = site_root + request.path
    page = request.GET.get('page', '')
    if page.isdigit() and int(page) > 1:
        canonical_url += f'?page={int(page)}'

    return {
        'site_config': site_config_for(request),
        'site_root': site_root,
        'canonical_url': canonical_url,
        # Empty when Turnstile is off; the contact forms then render without it.
        'turnstile_site_key': settings.TURNSTILE_SITE_KEY,
    }


# The flag shown for each language in the navbar's language switch (files in
# home/static/home/flags/). A language without one shows its code instead.
LANGUAGE_FLAGS = {'en': 'ca', 'hr': 'hr'}


def languages(request):
    """This page in each language the site shows, for hreflang links and the
    navbar's language switch. Empty while only English is on.
    """
    enabled = site_languages.enabled(site_config_for(request))
    if len(enabled) < 2:
        return {'language_links': [], 'default_language': settings.LANGUAGE_CODE}
    site_root = get_site_root(request)
    current = get_language()
    links = []
    for code, name in enabled:
        url = translate_url(site_root + request.path, code)
        flag = LANGUAGE_FLAGS.get(code)
        links.append({
            'code': code, 'name': name, 'url': url, 'current': code == current,
            'flag': f'home/flags/{flag}.svg' if flag else '',
        })
    return {'language_links': links, 'default_language': settings.LANGUAGE_CODE}
