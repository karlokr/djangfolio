"""Resume admin: the profile on one page, and each resume section (work,
education, projects, ...) on its own page with its bullet points as rows.

There is a single Resume; sections are attached to it automatically.
"""
from django import forms
from django.contrib import admin

from modeltranslation.admin import TranslationAdmin, TranslationTabularInline

from home.admin_mixins import SingletonAdminMixin
from resume.models import (
    AcademicExperience, AcademicExperienceItem, Education, ExpertiseItem,
    Resume, ResumeProject, ResumeProjectExperienceItem, Skill, SkillGroup,
    VolunteerExperienceItem, VolunteerWork, WorkExperience, WorkExperienceItem,
)

SORT_DATE_HELP = 'Entries are listed newest first by this date.'


def bullet_widget():
    return forms.Textarea(attrs={'rows': 2, 'class': 'admin-autogrow'})


class BulletInline(TranslationTabularInline):
    """A section's bullet points, one compact row each."""
    fk_name = 'experience'
    fields = ['text']
    verbose_name = 'Bullet point'
    verbose_name_plural = 'Bullet points'

    def get_extra(self, request, obj=None, **kwargs):
        return 0 if obj else 3

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'text':
            kwargs['widget'] = bullet_widget()
        return super().formfield_for_dbfield(db_field, request, **kwargs)


class ResumeSectionAdmin(TranslationAdmin):
    """An entry in one resume section, attached to the single Resume."""
    exclude = ['resume']
    list_per_page = 50

    def save_model(self, request, obj, form, change):
        if not obj.resume_id:
            obj.resume = Resume.objects.first() or Resume.get_solo()
        super().save_model(request, obj, form, change)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == 'pub_date' and field:
            field.label = 'Sort date'
            field.help_text = SORT_DATE_HELP
        return field


# ---- Profile -----------------------------------------------------------------

class ExpertiseInline(TranslationTabularInline):
    model = ExpertiseItem
    fields = ['text']
    verbose_name = 'Expertise paragraph'
    verbose_name_plural = 'Expertise'

    def get_extra(self, request, obj=None, **kwargs):
        return 0 if obj else 2

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'text':
            kwargs['widget'] = forms.Textarea(attrs={'rows': 3, 'class': 'admin-autogrow'})
        return super().formfield_for_dbfield(db_field, request, **kwargs)


@admin.register(Resume)
class ResumeAdmin(SingletonAdminMixin, TranslationAdmin):
    fieldsets = (
        ('Profile', {
            'fields': (('name', 'headline'), 'location', 'about_text'),
            'description': 'Shown at the top of the home page.',
        }),
        ('Contact & links', {
            'fields': ('email', ('github_username', 'github_link')),
        }),
    )
    inlines = [ExpertiseInline]

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'about_text':
            kwargs['widget'] = forms.Textarea(attrs={'rows': 6, 'class': 'admin-autogrow'})
        return super().formfield_for_dbfield(db_field, request, **kwargs)


# ---- Skills ------------------------------------------------------------------

class SkillInline(TranslationTabularInline):
    model = Skill
    fields = ['skill']
    verbose_name_plural = 'Skills in this group'

    def get_extra(self, request, obj=None, **kwargs):
        return 1 if obj else 5


@admin.register(SkillGroup)
class SkillGroupAdmin(TranslationAdmin):
    list_display = ['skill_group', 'skill_list']
    ordering = ['pk']  # the order the resume shows them in
    search_fields = ['skill_group', 'skill__skill']
    inlines = [SkillInline]

    @admin.display(description='Skills')
    def skill_list(self, obj):
        return ', '.join(s.skill for s in obj.skill_set.all())

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('skill_set')

    def save_formset(self, request, form, formset, change):
        resume = Resume.objects.first() or Resume.get_solo()
        for skill in formset.save(commit=False):
            if not skill.resume_id:
                skill.resume = resume
            skill.save()
        for skill in formset.deleted_objects:
            skill.delete()
        formset.save_m2m()


# ---- Sections ----------------------------------------------------------------

class WorkItemInline(BulletInline):
    model = WorkExperienceItem


@admin.register(WorkExperience)
class WorkExperienceAdmin(ResumeSectionAdmin):
    list_display = ['title', 'company', 'location', 'dates']
    search_fields = ['title', 'company']
    fieldsets = ((None, {'fields': (('title', 'company'), 'location', ('start_date', 'end_date'), 'pub_date')}),)
    inlines = [WorkItemInline]

    @admin.display(description='Dates')
    def dates(self, obj):
        return f'{obj.start_date} – {obj.end_date}'


@admin.register(Education)
class EducationAdmin(ResumeSectionAdmin):
    list_display = ['degree', 'institution', 'location']
    fieldsets = ((None, {'fields': ('degree', 'institution', 'location')}),)


class AcademicItemInline(BulletInline):
    model = AcademicExperienceItem


@admin.register(AcademicExperience)
class AcademicExperienceAdmin(ResumeSectionAdmin):
    list_display = ['experience_type', 'course', 'institution']
    fieldsets = ((None, {'fields': (('experience_type', 'course'), 'institution', 'pub_date')}),)
    inlines = [AcademicItemInline]


class ProjectItemInline(BulletInline):
    model = ResumeProjectExperienceItem


@admin.register(ResumeProject)
class ResumeProjectAdmin(ResumeSectionAdmin):
    list_display = ['name', 'institution', 'dates']
    fieldsets = ((None, {'fields': ('name', 'short_description', 'institution',
                                    ('start_date', 'end_date'), 'pub_date')}),)
    inlines = [ProjectItemInline]

    @admin.display(description='Dates')
    def dates(self, obj):
        return f'{obj.start_date} – {obj.end_date}'


class VolunteerItemInline(BulletInline):
    model = VolunteerExperienceItem


@admin.register(VolunteerWork)
class VolunteerWorkAdmin(ResumeSectionAdmin):
    list_display = ['title', 'institution', 'location', 'dates']
    fieldsets = ((None, {'fields': (('title', 'institution'), 'location', ('start_date', 'end_date'), 'pub_date')}),)
    inlines = [VolunteerItemInline]

    @admin.display(description='Dates')
    def dates(self, obj):
        return f'{obj.start_date} – {obj.end_date}'
