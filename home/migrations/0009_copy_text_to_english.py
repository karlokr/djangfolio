"""Copy the existing (English) text into the new *_en fields."""
from django.db import migrations
from django.db.models import F

FIELDS = {'SiteConfiguration': ['profile_image_alt_text', 'copyright_text', 'seo_title', 'meta_description']}


def copy_to_english(apps, schema_editor):
    for model_name, fields in FIELDS.items():
        model = apps.get_model('home', model_name)
        model.objects.update(**{f'{field}_en': F(field) for field in fields})


class Migration(migrations.Migration):

    dependencies = [
        ('home', '0008_siteconfiguration_copyright_text_en_and_more'),
    ]

    operations = [
        migrations.RunPython(copy_to_english, migrations.RunPython.noop),
    ]
