# Translations

One folder per language, created by `makemessages`:

    locale/<code>/LC_MESSAGES/django.po     templates and Python
    locale/<code>/LC_MESSAGES/djangojs.po   the site's JavaScript

The `.po` files are committed; the compiled `.mo` files are not (the Docker
build runs `compilemessages`). See "Adding a language" in the main README.
