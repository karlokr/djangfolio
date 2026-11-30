"""Copy the existing (English) text into the new *_en fields."""
from django.db import migrations
from django.db.models import F

FIELDS = {'Project': ['title', 'short_description', 'long_description', 'technology'], 'ProjectLink': ['text'], 'ProjectFeature': ['text'], 'ProjectSpecialThanks': ['text'], 'ProjectTeammate': ['text']}


def copy_to_english(apps, schema_editor):
    for model_name, fields in FIELDS.items():
        model = apps.get_model('projects', model_name)
        model.objects.update(**{f'{field}_en': F(field) for field in fields})


class Migration(migrations.Migration):

    dependencies = [
        ('projects', '0003_project_long_description_en_and_more'),
    ]

    operations = [
        migrations.RunPython(copy_to_english, migrations.RunPython.noop),
    ]
