from django.contrib import admin
from django.db import models

from modeltranslation.admin import TranslationAdmin

from .admin_mixins import SingletonAdminMixin
from .admin_widgets import ImagePreviewWidget
from .models import SiteConfiguration


@admin.register(SiteConfiguration)
class SiteConfigurationAdmin(SingletonAdminMixin, TranslationAdmin):
    """The site-wide settings: one row, edited in place."""

    formfield_overrides = {
        # Treat scheme-less URLs (e.g. "github.com/me") as https. This matches
        # the Django 6.0 default and silences Django 5.x's RemovedInDjango60Warning.
        models.URLField: {'assume_scheme': 'https'},
        models.ImageField: {'widget': ImagePreviewWidget},
    }

    fieldsets = (
        ('Identity', {
            'fields': ('full_name', ('profile_image', 'favicon'), 'profile_image_alt_text'),
            'description': 'Your name and pictures, used across the site and in link previews.',
        }),
        ('Email', {
            'fields': (('display_email', 'contact_email'),),
        }),
        ('Profiles', {
            'fields': (('github_username', 'github_url'), 'gitlab_url', ('x_username', 'x_url')),
            'description': 'Leave GitLab or X blank to hide their icons.',
        }),
        ('Navigation & footer', {
            'fields': ('show_projects_link', 'copyright_text'),
        }),
        ('Search engines', {
            'fields': ('seo_title', 'meta_description'),
            'description': 'How the home page appears in search results. Both are optional.',
        }),
    )
