from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
from django.core.mail import send_mail
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.views.decorators.http import require_POST
from django.conf import settings
from django.utils.translation import gettext
from home import seo, turnstile
from home.security import client_ip, rate_limited
from home.github import get_repos
from home.models import SiteConfiguration
from django.views.decorators.http import require_GET
from projects.models import SoftwareProject, MathPhysicsProject, WebProject
from django.db.models import Prefetch
from projects.models import ProjectImage
from resume.models import Resume, Skill, SkillGroup
import logging
from portfolio.htmx import wants_partial

logger = logging.getLogger(__name__)

# Create your views here.
# Everything the home page's project sections show of each project, fetched
# in one query per kind rather than one per project.
PROJECT_PREFETCH = (
    Prefetch('projectimage_set', queryset=ProjectImage.objects.order_by('pk')),
    'projectvideo_set',
    'projectfeature_set',
    'projectspecialthanks_set',
    'projectteammate_set',
    'liveprojectlink_set',
)

# The same for the resume's sections and their bullet points.
RESUME_PREFETCH = (
    'expertiseitem_set',
    'education_set',
    'workexperience_set__workexperienceitem_set',
    'academicexperience_set__academicexperienceitem_set',
    'resumeproject_set__resumeprojectexperienceitem_set',
    'volunteerwork_set__volunteerexperienceitem_set',
)


def home_page(request):
    software_projects = SoftwareProject.objects.order_by('-pub_date').prefetch_related(*PROJECT_PREFETCH)
    mathphysics_projects = MathPhysicsProject.objects.order_by('-pub_date').prefetch_related(*PROJECT_PREFETCH)
    web_projects = WebProject.objects.order_by('-pub_date').prefetch_related(*PROJECT_PREFETCH)
    resume = Resume.objects.prefetch_related(*RESUME_PREFETCH).first()

    # Each group with this resume's skills in it (skill.skills), in one
    # query, instead of the template checking every skill against every group.
    skill_groups = SkillGroup.objects.prefetch_related(Prefetch(
        'skill_set',
        queryset=Skill.objects.filter(resume=resume).order_by('pk'),
        to_attr='skills',
    ))
    config = SiteConfiguration.get_solo()
    context = {
        'software_projects': software_projects,
        'mathphysics_projects': mathphysics_projects,
        'web_projects': web_projects,
        'resume': resume,
        'skill_groups': skill_groups,
        'active_page': 'home',
        'page_title': seo.home_title(config, resume),
        'page_description': seo.home_description(config, resume),
        'structured_data': [
            seo.person(request, config, resume, seo.home_description(config, resume)),
            seo.website(request, config),
        ],
    }
    
    # Return partial template for HTMX requests
    template = 'home/index_partial.html' if wants_partial(request) else 'home/index.html'
    return render(request, template, context)


# Contact form limits: messages per visitor per hour, and field lengths.
CONTACT_RATE_LIMIT = 5
CONTACT_RATE_WINDOW = 60 * 60
CONTACT_MAX_LENGTHS = {'name': 200, 'email': 254, 'subject': 200, 'message': 5000}
# Hidden form field real visitors never see; bots that fill it in are dropped.
CONTACT_HONEYPOT_FIELD = 'website'


def _contact_error(message, status=400):
    return JsonResponse({'status': 'error', 'message': message}, status=status)


def _contact_thanks():
    return JsonResponse({
        'status': 'success',
        'message': gettext('Thank you, your message has been received.'),
    })


@require_POST
def send_contact_email(request):
    """Handle contact form submissions.

    Protected by CSRF (the forms carry {% csrf_token %}), a per-visitor rate
    limit, a honeypot field and, when configured, Cloudflare Turnstile.
    """
    try:
        if request.POST.get(CONTACT_HONEYPOT_FIELD):
            # Pretend it worked so the bot has nothing to learn from.
            logger.info('Contact form honeypot triggered; message dropped')
            return _contact_thanks()

        if rate_limited(f'contact:{client_ip(request)}', CONTACT_RATE_LIMIT, CONTACT_RATE_WINDOW):
            logger.warning('Contact form rate limit hit')
            return _contact_error(
                gettext('Too many messages. Please try again later.'), status=429
            )

        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        subject = request.POST.get('subject', '').strip()
        message = request.POST.get('message', '').strip()

        # Validate required fields
        if not name:
            return _contact_error(gettext('Name is required'))
        if not email:
            return _contact_error(gettext('Email is required'))
        if not message:
            return _contact_error(gettext('Message is required'))

        values = {'name': name, 'email': email, 'subject': subject, 'message': message}
        too_long = {
            'name': gettext('Name is too long'),
            'email': gettext('Email is too long'),
            'subject': gettext('Subject is too long'),
            'message': gettext('Message is too long'),
        }
        for field, limit in CONTACT_MAX_LENGTHS.items():
            if len(values[field]) > limit:
                return _contact_error(too_long[field])

        try:
            validate_email(email)
        except ValidationError:
            return _contact_error(gettext('Please enter a valid email address'))

        if turnstile.enabled() and not turnstile.verify(
            request.POST.get(turnstile.TOKEN_FIELD, ''), client_ip(request)
        ):
            return _contact_error(gettext('Verification failed. Please try again.'), status=403)

        # Create email content
        email_subject = f"Portfolio Contact: {subject}" if subject else "Portfolio Contact Form"
        email_body = f"""
New contact form submission:

Name: {name}
Email: {email}
Subject: {subject}

Message:
{message}
"""
        
        # Log email configuration for debugging
        logger.info(f"Attempting to send email with backend: {settings.EMAIL_BACKEND}")
        logger.info(f"Email host: {settings.EMAIL_HOST}:{settings.EMAIL_PORT}")
        logger.info(f"From: {settings.DEFAULT_FROM_EMAIL}, To: {settings.CONTACT_EMAIL}")
        
        # Send email
        try:
            send_mail(
                subject=email_subject,
                message=email_body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.CONTACT_EMAIL],
                fail_silently=False,
            )
            logger.info(f"Contact email successfully sent from {name} ({email})")
        except Exception as email_error:
            logger.error(f"Failed to send email: {str(email_error)}")
            logger.exception("Full email error traceback:")
            raise
        
        return _contact_thanks()

    except Exception as e:
        logger.error(f"Error in contact form handler: {str(e)}")
        return JsonResponse({
            'status': 'error',
            'message': gettext('An error occurred while sending your message. Please try again later.')
        }, status=500)


@require_GET
def github_repos(request):
    """The home page's GitHub repo list, served from the server-side cache.

    See home/github.py: GitHub is called at most once an hour, so visitors
    never hit GitHub's per-IP rate limit.
    """
    username = SiteConfiguration.get_solo().github_username
    repos = get_repos(username)
    if repos is None:
        return JsonResponse({'username': username, 'repos': []}, status=503)
    response = JsonResponse({'username': username, 'repos': repos})
    # Let browsers reuse it briefly; the server cache does the real work.
    response['Cache-Control'] = 'public, max-age=300'
    return response


# Blog tag and category filters combine into an endless set of URLs, so
# crawlers are kept off them. Pagination (?page=N) stays crawlable.
ROBOTS_TXT = """User-agent: *
Disallow: /blog/?*category=
Disallow: /blog/?*tag=
Disallow: /*/blog/?*category=
Disallow: /*/blog/?*tag=
"""


@require_GET
def robots_txt(request):
    sitemap_line = f'\nSitemap: {seo.site_root(request)}/sitemap.xml\n'
    response = HttpResponse(ROBOTS_TXT + sitemap_line, content_type='text/plain')
    response['Cache-Control'] = 'public, max-age=86400'
    return response
