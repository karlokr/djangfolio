"""Copy the existing (English) text into the new *_en fields."""
from django.db import migrations
from django.db.models import F

FIELDS = {'Resume': ['headline', 'location', 'about_text'], 'ExpertiseItem': ['text'], 'WorkExperienceItem': ['text'], 'AcademicExperienceItem': ['text'], 'ResumeProjectExperienceItem': ['text'], 'VolunteerExperienceItem': ['text'], 'SkillGroup': ['skill_group'], 'Skill': ['skill'], 'Education': ['degree', 'institution', 'location'], 'WorkExperience': ['title', 'company', 'location', 'start_date', 'end_date'], 'AcademicExperience': ['experience_type', 'course', 'institution'], 'ResumeProject': ['name', 'short_description', 'institution', 'start_date', 'end_date'], 'VolunteerWork': ['title', 'institution', 'location', 'start_date', 'end_date']}


def copy_to_english(apps, schema_editor):
    for model_name, fields in FIELDS.items():
        model = apps.get_model('resume', model_name)
        model.objects.update(**{f'{field}_en': F(field) for field in fields})


class Migration(migrations.Migration):

    dependencies = [
        ('resume', '0003_academicexperience_course_en_and_more'),
    ]

    operations = [
        migrations.RunPython(copy_to_english, migrations.RunPython.noop),
    ]
