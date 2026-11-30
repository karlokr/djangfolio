from django import forms
from django.contrib import admin
from django.db import models

from modeltranslation.admin import TranslationAdmin

from . import languages
from .admin_mixins import SingletonAdminMixin
from .admin_widgets import ImagePreviewWidget
from .models import SiteConfiguration


class SiteConfigurationForm(forms.ModelForm):
    # Checkboxes for the languages that can be switched on (all but English);
    # stored as a list of codes.
    extra_languages = forms.MultipleChoiceField(
        label='Languages',
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text=SiteConfiguration._meta.get_field('extra_languages').help_text,
    )

    class Meta:
        model = SiteConfiguration
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['extra_languages'].choices = languages.optional()

    def clean_extra_languages(self):
        # Keep the order of settings.LANGUAGES, whatever order they arrive in.
        chosen = set(self.cleaned_data['extra_languages'])
        return [code for code, _name in languages.optional() if code in chosen]


@admin.register(SiteConfiguration)
class SiteConfigurationAdmin(SingletonAdminMixin, TranslationAdmin):
    """The site-wide settings: one row, edited in place."""

    form = SiteConfigurationForm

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
        ('Languages', {
            'fields': ('extra_languages',),
        }),
        ('Navigation & footer', {
            'fields': ('show_projects_link', 'copyright_text'),
        }),
        ('Search engines', {
            'fields': ('seo_title', 'meta_description'),
            'description': 'How the home page appears in search results. Both are optional.',
        }),
    )
