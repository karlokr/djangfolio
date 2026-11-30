"""Project fields stored per language (see MODELTRANSLATION_* in settings)."""
from modeltranslation.translator import TranslationOptions, register

from .models import (
    CompanyProjectLink, GitHubProjectLink, InstitutionProjectLink, LiveProjectLink,
    MathPhysicsProject, PlayStoreProjectLink, Project, ProjectFeature, ProjectLink,
    ProjectSpecialThanks, ProjectTeammate, SoftwareProject, WebProject, WebsiteProjectLink,
)


@register(Project)
class ProjectTranslation(TranslationOptions):
    fields = ('title', 'short_description', 'long_description', 'technology')


# The project types inherit the translated fields from Project.
@register([SoftwareProject, WebProject, MathPhysicsProject])
class ProjectTypeTranslation(TranslationOptions):
    fields = ()


@register(ProjectLink)
class ProjectLinkTranslation(TranslationOptions):
    fields = ('text',)


@register([GitHubProjectLink, CompanyProjectLink, LiveProjectLink, InstitutionProjectLink,
           WebsiteProjectLink, PlayStoreProjectLink])
class ProjectLinkTypeTranslation(TranslationOptions):
    fields = ()


@register(ProjectFeature)
class ProjectFeatureTranslation(TranslationOptions):
    fields = ('text',)


@register([ProjectSpecialThanks, ProjectTeammate])
class ProjectPeopleTranslation(TranslationOptions):
    fields = ('text',)
