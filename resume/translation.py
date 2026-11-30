"""Resume fields stored per language (see MODELTRANSLATION_* in settings)."""
from modeltranslation.translator import TranslationOptions, register

from .models import (
    AcademicExperience, AcademicExperienceItem, Education, ExpertiseItem, Resume,
    ResumeProject, ResumeProjectExperienceItem, Skill, SkillGroup, VolunteerExperienceItem,
    VolunteerWork, WorkExperience, WorkExperienceItem,
)


@register(Resume)
class ResumeTranslation(TranslationOptions):
    fields = ('headline', 'location', 'about_text')


@register([ExpertiseItem, WorkExperienceItem, AcademicExperienceItem,
           ResumeProjectExperienceItem, VolunteerExperienceItem])
class TextItemTranslation(TranslationOptions):
    fields = ('text',)


@register(SkillGroup)
class SkillGroupTranslation(TranslationOptions):
    fields = ('skill_group',)


@register(Skill)
class SkillTranslation(TranslationOptions):
    fields = ('skill',)


@register(Education)
class EducationTranslation(TranslationOptions):
    fields = ('degree', 'institution', 'location')


@register(WorkExperience)
class WorkExperienceTranslation(TranslationOptions):
    fields = ('title', 'company', 'location', 'start_date', 'end_date')


@register(AcademicExperience)
class AcademicExperienceTranslation(TranslationOptions):
    fields = ('experience_type', 'course', 'institution')


@register(ResumeProject)
class ResumeProjectTranslation(TranslationOptions):
    fields = ('name', 'short_description', 'institution', 'start_date', 'end_date')


@register(VolunteerWork)
class VolunteerWorkTranslation(TranslationOptions):
    fields = ('title', 'institution', 'location', 'start_date', 'end_date')
