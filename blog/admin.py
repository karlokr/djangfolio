from django import forms
from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html
from markdownx.admin import MarkdownxModelAdmin
from .models import BlogPost, BlogCategory, BlogTag


@admin.register(BlogPost)
class BlogPostAdmin(MarkdownxModelAdmin):
    list_display = ['thumbnail', 'title', 'status', 'created_date', 'category_list']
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

    @admin.display(description='Categories')
    def category_list(self, obj):
        return ', '.join(c.name for c in obj.categories.all())

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        placeholders = {
            'title': 'Post title',
            'slug': 'post-address',
            'excerpt': 'One or two sentences that make people want to read it.',
            'content': 'Write your post in Markdown...',
            'featured_image_caption': 'Optional caption',
        }
        for name, text in placeholders.items():
            if name in form.base_fields:
                form.base_fields[name].widget.attrs['placeholder'] = text
        form.base_fields['excerpt'].widget.attrs['rows'] = 3
        # A one-row textarea, so long titles wrap instead of scrolling sideways
        # (the editor script grows it and keeps Enter from adding newlines).
        title = form.base_fields['title']
        title.widget = forms.Textarea(attrs={
            'rows': 1, 'class': 'pe-title', 'maxlength': title.max_length,
            'placeholder': 'Post title', 'autocomplete': 'off',
        })
        return form


class TaxonomyAdmin(admin.ModelAdmin):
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
