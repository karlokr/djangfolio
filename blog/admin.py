from django import forms
from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html
from django.conf import settings
from markdownx.admin import MarkdownxModelAdmin
from modeltranslation.admin import TranslationAdmin
from home.admin_mixins import TranslationStatusMixin, translation_pill
from .models import BlogPost, BlogCategory, BlogTag


@admin.register(BlogPost)
class BlogPostAdmin(TranslationStatusMixin, TranslationAdmin, MarkdownxModelAdmin):
    list_display = ['thumbnail', 'title', 'status', 'translated', 'created_date', 'category_list']
    list_display_links = ['thumbnail', 'title']
    list_filter = ['published', 'categories']
    list_per_page = 50
    search_fields = ['title', 'content', 'excerpt']
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'created_date'
    # Searchable chips instead of the two-box picker (needs search_fields on
    # the category and tag admins below).
    autocomplete_fields = ['categories', 'tags']
    # The change form uses a writing layout (templates/admin/blog/blogpost/
    # change_form.html); these fieldsets still drive which fields the form has.
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'slug', 'author', 'excerpt')
        }),
        ('Content', {
            'fields': ('content', 'featured_image', 'featured_image_caption'),
            'description': 'Use Markdown for formatting. Code blocks: ```python your code here```'
        }),
        ('Organization', {
            'fields': ('categories', 'tags')
        }),
        ('Publishing', {
            'fields': ('published', 'created_date')
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('categories')

    @admin.display(description='')
    def thumbnail(self, obj):
        if not obj.featured_image:
            return format_html('<span class="admin-thumb admin-thumb-empty"></span>')
        return format_html('<img class="admin-thumb" src="{}" alt="" loading="lazy">', obj.featured_image.url)

    @admin.display(description='Status', ordering='published')
    def status(self, obj):
        if obj.published:
            return format_html('<span class="admin-pill admin-pill-ok">Published</span>')
        return format_html('<span class="admin-pill">Draft</span>')

    @admin.display(description='Translation')
    def translated(self, obj):
        return translation_pill(obj, ('title', 'excerpt', 'content'))

    @admin.display(description='Categories')
    def category_list(self, obj):
        return ', '.join(c.name for c in obj.categories.all())

    def render_change_form(self, request, context, *args, **kwargs):
        # The editor template lays out each language's fields together.
        form = context['adminform'].form
        context['pe_languages'] = [
            {
                'code': code, 'name': name,
                'title': form[f'title_{code}'], 'excerpt': form[f'excerpt_{code}'],
                'content': form[f'content_{code}'],
                'caption': form[f'featured_image_caption_{code}'],
            }
            for code, name in settings.LANGUAGES
            if f'title_{code}' in form.fields
        ]
        return super().render_change_form(request, context, *args, **kwargs)

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        fields = form.base_fields
        if 'slug' in fields:
            fields['slug'].widget.attrs['placeholder'] = 'post-address'
        # Each text field exists once per language (title_en, title_hr, ...);
        # the Croatian ones show the English text as their placeholder
        # (admin.js), so these only go on the English fields.
        placeholders = {
            'title': 'Post title',
            'excerpt': 'One or two sentences that make people want to read it.',
            'content': 'Write your post in Markdown...',
            'featured_image_caption': 'Optional caption',
        }
        for code, _name in settings.LANGUAGES:
            for name, text in placeholders.items():
                field = fields.get(f'{name}_{code}')
                if field and code == settings.MODELTRANSLATION_DEFAULT_LANGUAGE:
                    field.widget.attrs['placeholder'] = text
            if f'excerpt_{code}' in fields:
                fields[f'excerpt_{code}'].widget.attrs['rows'] = 3
            # A one-row textarea, so long titles wrap instead of scrolling
            # sideways (the editor script grows it and keeps Enter from adding
            # newlines). Keeps modeltranslation's classes.
            title = fields.get(f'title_{code}')
            if title:
                attrs = dict(title.widget.attrs)
                attrs.update({'rows': 1, 'maxlength': title.max_length, 'autocomplete': 'off'})
                attrs['class'] = (attrs.get('class', '') + ' pe-title').strip()
                title.widget = forms.Textarea(attrs=attrs)
        return form


class TaxonomyAdmin(TranslationAdmin):
    """Categories and tags: name, address and how many posts use each."""
    list_display = ['name', 'slug', 'post_count']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']
    ordering = ['name']
    list_per_page = 100

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(num_posts=Count('posts'))

    @admin.display(description='Posts', ordering='num_posts')
    def post_count(self, obj):
        return obj.num_posts


@admin.register(BlogCategory)
class BlogCategoryAdmin(TaxonomyAdmin):
    fields = ['name', 'slug', 'description']


@admin.register(BlogTag)
class BlogTagAdmin(TaxonomyAdmin):
    pass
