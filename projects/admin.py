"""Portfolio project admin: one form per project type, with its images,
videos, details and links as compact rows. Link groups with no links start
collapsed.
"""
from django import forms
from django.contrib import admin
from django.db import models
from django.urls import reverse
from django.utils.html import format_html

from modeltranslation.admin import TranslationAdmin, TranslationTabularInline

from home.admin_mixins import TranslationStatusMixin, translation_pill
from home.admin_widgets import ImagePreviewWidget
from projects.models import (
    CompanyProjectLink, GitHubProjectLink, InstitutionProjectLink, LiveProjectLink,
    MathPhysicsProject, PlayStoreProjectLink, ProjectFeature, ProjectImage,
    ProjectSpecialThanks, ProjectTeammate, ProjectVideo, SoftwareProject,
    WebProject, WebsiteProjectLink,
)


class RowsMixin:
    """Compact rows; an empty group starts collapsed on an existing project."""
    extra = 0
    collapse_when_empty = True

    def get_extra(self, request, obj=None, **kwargs):
        return 0 if obj else 1

    def get_formset(self, request, obj=None, **kwargs):
        empty = obj is None or not self.model.objects.filter(project=obj).exists()
        self.classes = ['collapse'] if (self.collapse_when_empty and empty and obj) else []
        return super().get_formset(request, obj, **kwargs)


class RowsInline(RowsMixin, admin.TabularInline):
    """Rows of a model with nothing to translate (images, videos)."""


class TranslatedRowsInline(RowsMixin, TranslationTabularInline):
    """Rows with text in each language (one column per language)."""


class ImageInline(RowsInline):
    model = ProjectImage
    collapse_when_empty = False
    verbose_name_plural = 'Images'
    formfield_overrides = {models.ImageField: {'widget': ImagePreviewWidget}}


class VideoInline(RowsInline):
    model = ProjectVideo
    verbose_name_plural = 'Videos'

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == 'video':
            field.help_text = 'Path to the video file, e.g. media/projects/2020/08/12/demo.mp4'
        return field


class FeatureInline(TranslatedRowsInline):
    model = ProjectFeature
    collapse_when_empty = False
    verbose_name_plural = 'Features'


class SpecialThanksInline(TranslatedRowsInline):
    model = ProjectSpecialThanks
    verbose_name_plural = 'Special thanks'


class TeammatesInline(TranslatedRowsInline):
    model = ProjectTeammate
    verbose_name_plural = 'Teammates'


class LinkInline(TranslatedRowsInline):
    fields = ['text', 'exact_url', 'pretty_url']


class LiveLinkInline(LinkInline):
    model = LiveProjectLink
    verbose_name_plural = 'Links: live site'


class GithubLinkInline(LinkInline):
    model = GitHubProjectLink
    verbose_name_plural = 'Links: GitHub'


class WebsiteLinkInline(LinkInline):
    model = WebsiteProjectLink
    verbose_name_plural = 'Links: website'


class CompanyLinkInline(LinkInline):
    model = CompanyProjectLink
    verbose_name_plural = 'Links: company'


class InstitutionLinkInline(LinkInline):
    model = InstitutionProjectLink
    verbose_name_plural = 'Links: institution'


class PlayStoreLinkInline(LinkInline):
    model = PlayStoreProjectLink
    verbose_name_plural = 'Links: Play Store'


class ProjectAdmin(TranslationStatusMixin, TranslationAdmin):
    prepopulated_fields = {'slug': ('title',)}
    list_display = ['thumbnail', 'title', 'technology', 'translated', 'pub_date', 'page_link']
    list_display_links = ['thumbnail', 'title']
    search_fields = ['title', 'technology', 'short_description']
    ordering = ['-pub_date']
    inlines = [
        ImageInline, VideoInline, FeatureInline, TeammatesInline, SpecialThanksInline,
        LiveLinkInline, GithubLinkInline, WebsiteLinkInline, CompanyLinkInline,
        InstitutionLinkInline, PlayStoreLinkInline,
    ]
    basics = ('title', 'slug', 'technology')

    def get_fieldsets(self, request, obj=None):
        # Each translated field expands to one per language (title_en, title_hr).
        return self._patch_fieldsets((
            ('Project', {'fields': self.basics}),
            ('Descriptions', {
                'fields': ('short_description', 'long_description'),
                'description': 'HTML is allowed in both. The short one shows on the home '
                               'page and in lists; the long one on the project page.',
            }),
            ('Placement', {
                'fields': (('pub_date', 'css_id'),),
                'description': 'Projects are listed newest first by date. The anchor is the '
                               'id used for links to this project on the home page.',
            }),
        ))

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name in ('short_description', 'long_description'):
            rows = 3 if db_field.name.startswith('short') else 8
            kwargs['widget'] = forms.Textarea(attrs={'rows': rows, 'class': 'admin-autogrow vLargeTextField'})
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == 'pub_date' and field:
            field.label = 'Sort date'
        if db_field.name == 'css_id' and field:
            field.label = 'Home page anchor'
        return field

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('projectimage_set')

    @admin.display(description='')
    def thumbnail(self, obj):
        image = next(iter(obj.projectimage_set.all()), None)
        if not image:
            return format_html('<span class="admin-thumb admin-thumb-empty"></span>')
        return format_html('<img class="admin-thumb" src="{}" alt="" loading="lazy">', image.image.url)

    @admin.display(description='Translation')
    def translated(self, obj):
        return translation_pill(obj, ('title', 'short_description', 'long_description'))

    @admin.display(description='Page')
    def page_link(self, obj):
        return format_html('<a href="{}" target="_blank" rel="noopener">View &#8599;</a>',
                           reverse('projects:project_detail', args=[obj.slug]))


@admin.register(SoftwareProject)
class SoftwareProjectAdmin(ProjectAdmin):
    pass


@admin.register(WebProject)
class WebProjectAdmin(ProjectAdmin):
    pass


@admin.register(MathPhysicsProject)
class MathPhysicsProjectAdmin(ProjectAdmin):
    basics = ('title', 'slug', 'technology', 'preview_type')

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'preview_type':
            kwargs['widget'] = forms.Select(choices=[('pdf', 'PDF thumbnail'), ('img', 'Image')])
        return super().formfield_for_dbfield(db_field, request, **kwargs)
