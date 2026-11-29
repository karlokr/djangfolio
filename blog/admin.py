from django import forms
from django.contrib import admin
from markdownx.admin import MarkdownxModelAdmin
from .models import BlogPost, BlogCategory, BlogTag


@admin.register(BlogPost)
class BlogPostAdmin(MarkdownxModelAdmin):
    list_display = ['title', 'author', 'created_date', 'published']
    list_filter = ['published', 'created_date', 'categories']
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


@admin.register(BlogCategory)
class BlogCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']


@admin.register(BlogTag)
class BlogTagAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']
