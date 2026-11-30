"""Copy the existing (English) text into the new *_en fields."""
from django.db import migrations
from django.db.models import F

FIELDS = {'BlogPost': ['title', 'excerpt', 'content', 'featured_image_caption'], 'BlogCategory': ['name', 'description'], 'BlogTag': ['name']}


def copy_to_english(apps, schema_editor):
    for model_name, fields in FIELDS.items():
        model = apps.get_model('blog', model_name)
        model.objects.update(**{f'{field}_en': F(field) for field in fields})


class Migration(migrations.Migration):

    dependencies = [
        ('blog', '0005_blogcategory_description_en_and_more'),
    ]

    operations = [
        migrations.RunPython(copy_to_english, migrations.RunPython.noop),
    ]
