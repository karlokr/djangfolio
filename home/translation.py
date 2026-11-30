"""Site Configuration fields stored per language (see MODELTRANSLATION_* in settings)."""
from modeltranslation.translator import TranslationOptions, register

from .models import SiteConfiguration


@register(SiteConfiguration)
class SiteConfigurationTranslation(TranslationOptions):
    fields = ('profile_image_alt_text', 'copyright_text', 'seo_title', 'meta_description')
