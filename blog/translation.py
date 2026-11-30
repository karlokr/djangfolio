"""Blog fields stored per language (see MODELTRANSLATION_* in settings)."""
from modeltranslation.translator import TranslationOptions, register

from .models import BlogCategory, BlogPost, BlogTag


@register(BlogPost)
class BlogPostTranslation(TranslationOptions):
    fields = ('title', 'excerpt', 'content', 'featured_image_caption')


@register(BlogCategory)
class BlogCategoryTranslation(TranslationOptions):
    fields = ('name', 'description')


@register(BlogTag)
class BlogTagTranslation(TranslationOptions):
    fields = ('name',)
