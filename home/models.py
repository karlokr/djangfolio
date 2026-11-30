from django.db import models
from django.core.exceptions import ValidationError

# Create your models here.

class SiteConfiguration(models.Model):
    """
    Singleton model to store site-wide configuration settings.
    This centralizes all PII and configurable site settings.
    Only one instance should exist.
    """
    # Personal Information
    full_name = models.CharField(
        max_length=100, 
        default='Your Name',
        help_text='Full name displayed on the site'
    )
    
    # Email Addresses
    contact_email = models.EmailField(
        default='contact@example.com',
        help_text='Email address where contact form submissions are sent'
    )
    display_email = models.EmailField(
        default='hello@example.com',
        help_text='Email address displayed publicly on the site'
    )
    
    # Social Media Links
    github_username = models.CharField(
        max_length=100,
        default='yourusername',
        help_text='GitHub username (without @) - used for API calls'
    )
    github_url = models.URLField(
        default='https://github.com/yourusername',
        help_text='Full GitHub profile URL'
    )
    gitlab_url = models.URLField(
        default='',
        blank=True,
        help_text='Full GitLab profile URL (leave blank to hide the GitLab link)'
    )
    x_username = models.CharField(
        max_length=100,
        default='yourusername',
        blank=True,
        help_text='X (Twitter) username (without @)'
    )
    x_url = models.URLField(
        default='https://x.com/yourusername',
        blank=True,
        help_text='Full X (Twitter) profile URL'
    )
    
    # Copyright Information
    copyright_text = models.CharField(
        max_length=200,
        default='Your Name. All rights reserved.',
        help_text='Copyright text displayed in footer (year is added automatically)'
    )
    
    # Profile Image
    profile_image = models.ImageField(
        upload_to='profile/',
        blank=True,
        null=True,
        help_text='Profile image (recommended size: 400x400px or larger, square aspect ratio)'
    )
    profile_image_alt_text = models.CharField(
        max_length=100,
        default='Profile Photo',
        help_text='Alt text for profile image (for accessibility)'
    )
    
    # Favicon
    favicon = models.ImageField(
        upload_to='favicon/',
        blank=True,
        null=True,
        help_text='Site favicon (recommended size: 32x32px or 64x64px, .png or .ico format)'
    )
    
    # Feature Flags
    show_projects_link = models.BooleanField(
        default=True,
        help_text='Show the Projects link in the navigation bar'
    )

    # Languages besides English that the site shows (codes from
    # settings.LANGUAGES; see home/languages.py). Empty: English only.
    extra_languages = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Languages',
        help_text='Languages the site is shown in besides English, which is always on. '
                  'Each gets its own addresses (/hr/…), a flag in the navigation bar, '
                  'and its fields in the admin.',
    )

    # Search engines (both optional; see home/templates/home/seo_title.txt
    # and seo_description.txt for what is used when they're blank)
    seo_title = models.CharField(
        max_length=70,
        blank=True,
        help_text='Home page title in search results and browser tabs. Leave blank '
                  'for "<name> | <resume headline>". Keep it under about 60 characters.'
    )
    meta_description = models.CharField(
        max_length=300,
        blank=True,
        help_text='Home page summary in search results. Leave blank to use the start '
                  'of the resume\'s about text. Search engines show about 155 characters.'
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Site Configuration'
        verbose_name_plural = 'Site Configuration'
    
    def save(self, *args, **kwargs):
        """Ensure only one instance exists (singleton pattern)"""
        if not self.pk and SiteConfiguration.objects.exists():
            raise ValidationError('Only one Site Configuration instance is allowed. Please edit the existing one.')
        return super().save(*args, **kwargs)
    
    @classmethod
    def get_solo(cls):
        """Get the singleton instance, create with defaults if doesn't exist"""
        obj, created = cls.objects.get_or_create(pk=1)
        return obj
    
    def __str__(self):
        return f'Site Configuration for {self.full_name}'



def site_config_for(request):
    """The Site Configuration, read once per request."""
    config = getattr(request, '_site_config', None)
    if config is None:
        config = SiteConfiguration.get_solo()
        request._site_config = config
    return config
