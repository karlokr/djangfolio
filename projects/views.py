from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext
from django.db.models import Prefetch
from projects.models import Project, ProjectImage
from home import seo
from home.models import SiteConfiguration
from home.templatetags.custom_filters import seo_description
from portfolio.htmx import wants_partial

# Create your views here.
def projects_list(request):
    # The cards show each project's first image: fetched for all projects in one query.
    projects = Project.objects.prefetch_related(
        Prefetch('projectimage_set', queryset=ProjectImage.objects.order_by('pk')),
    )
    name = SiteConfiguration.get_solo().full_name
    context = {
        'page_title': seo.page_title(gettext('Projects'), name),
        'page_description': seo.listing_description(
            gettext('Projects by %(name)s including %(items)s.'),
            gettext('Projects by %(name)s.'),
            [p.title for p in projects],
            name=name,
        ),
        'projects': projects,
        'active_page': 'projects',
    }
    # Return partial template for HTMX requests
    template = 'projects/projects_list_partial.html' if wants_partial(request) else 'projects/projects_list.html'
    return render(request, template, context)

def project_detail(request, slug):
    project = get_object_or_404(Project, slug=slug)
    config = SiteConfiguration.get_solo()
    trail = [(gettext('Home'), reverse('home:home_page'))]
    if config.show_projects_link:
        trail.append((gettext('Projects'), reverse('projects:projects_list')))
    trail.append((project.title, request.path))
    context = {
        'page_title': seo.page_title(project.title, config.full_name),
        'page_description': seo_description(project.short_description),
        'structured_data': [seo.breadcrumbs(request, *trail)],
        'project': project,
        'active_page': 'projects',
    }
    # Return partial template for HTMX requests
    template = 'projects/project_detail_partial.html' if wants_partial(request) else 'projects/project_detail.html'
    return render(request, template, context)


def project_detail_by_id(request, pk):
    """Old /projects/<id>/ addresses: a permanent redirect to /projects/<slug>/."""
    return redirect(get_object_or_404(Project, pk=pk), permanent=True)
