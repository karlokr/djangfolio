"""The admin site: grouped navigation and a dashboard home page.

Registered as the default admin site (see ``portfolio.apps``), so
``@admin.register`` and ``admin.site`` keep working everywhere.
"""
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import NoReverseMatch, path, reverse
from django.utils.text import slugify

# Sidebar and dashboard sections, in order: (title, [(app_label, model_name,
# label), ...]). Models not listed here end up in "Other" at the end.
NAV = [
    ('Blog', [
        ('blog', 'blogpost', 'Posts'),
        ('blog', 'blogcategory', 'Categories'),
        ('blog', 'blogtag', 'Tags'),
    ]),
    ('Portfolio', [
        ('projects', 'softwareproject', 'Software'),
        ('projects', 'webproject', 'Web'),
        ('projects', 'mathphysicsproject', 'Math & physics'),
    ]),
    ('Resume', [
        ('resume', 'resume', 'Profile & expertise'),
        ('resume', 'skillgroup', 'Skills'),
        ('resume', 'workexperience', 'Work experience'),
        ('resume', 'education', 'Education'),
        ('resume', 'academicexperience', 'Academic experience'),
        ('resume', 'resumeproject', 'Projects'),
        ('resume', 'volunteerwork', 'Volunteer work'),
    ]),
    ('Site', [
        ('home', 'siteconfiguration', 'Site configuration'),
    ]),
    ('Accounts & security', [
        ('auth', 'user', 'Users'),
        ('auth', 'group', 'Groups'),
        ('otp_totp', 'totpdevice', 'Authenticator apps'),
        ('otp_static', 'staticdevice', 'Backup codes'),
        ('axes', 'accessattempt', 'Login attempts'),
        ('axes', 'accessfailurelog', 'Login failures'),
        ('axes', 'accesslog', 'Login log'),
    ]),
]


class PortfolioAdminSite(admin.AdminSite):
    site_header = 'Site admin'
    site_title = 'Site admin'
    index_title = 'Dashboard'

    # ---- Two-factor sign-in (portfolio/two_factor.py) ----------------------

    def has_permission(self, request):
        """Staff who have also entered a code from their authenticator app."""
        from portfolio.two_factor import is_verified
        return super().has_permission(request) and is_verified(request.user)

    def login(self, request, extra_context=None):
        """The password step; signed in with a password already, the code step."""
        from portfolio.two_factor import _with_next, needs_second_step
        if request.method == 'GET' and needs_second_step(request):
            return redirect(_with_next(reverse(f'{self.name}:two_factor'), request))
        return super().login(request, extra_context)

    def get_urls(self):
        from portfolio import two_factor
        urls = [
            path('two-factor/', lambda r: two_factor.verify(r, self), name='two_factor'),
            path('two-factor/setup/', lambda r: two_factor.setup(r, self), name='two_factor_setup'),
            path('two-factor/sign-out/', lambda r: two_factor.cancel(r, self), name='two_factor_cancel'),
        ]
        return urls + super().get_urls()

    def each_context(self, request):
        context = super().each_context(request)
        from django.conf import settings
        try:
            from home import languages
            from home.models import SiteConfiguration
            config = SiteConfiguration.get_solo()
            name = config.full_name
            # The languages whose fields the forms show (admin.js hides the rest).
            context['admin_languages'] = languages.enabled(config)
        except Exception:
            name = ''
            context['admin_languages'] = [(settings.LANGUAGE_CODE, settings.LANGUAGE_CODE)]
        context['site_owner_name'] = name
        context['site_owner_first_name'] = name.split()[0] if name.split() else ''
        return context

    def get_app_list(self, request, app_label=None):
        """The registered models, regrouped into the sections in NAV."""
        apps = super().get_app_list(request, app_label)
        models = {}
        for app in apps:
            for model in app['models']:
                models[(app['app_label'], model['object_name'].lower())] = (app, model)

        grouped = []
        used = set()
        for title, entries in NAV:
            section = []
            for app_label_, model_name, label in entries:
                found = models.get((app_label_, model_name))
                if not found:
                    continue
                used.add((app_label_, model_name))
                model = dict(found[1], name=label)
                section.append(model)
            if section:
                grouped.append({
                    'name': title,
                    'app_label': slugify(title),
                    'app_url': section[0]['admin_url'],
                    'has_module_perms': True,
                    'models': section,
                })
        leftovers = [m for key, (app, m) in models.items() if key not in used]
        if leftovers:
            grouped.append({
                'name': 'Other', 'app_label': 'other', 'app_url': '',
                'has_module_perms': True, 'models': leftovers,
            })
        if app_label:
            # Per-app index pages keep Django's single-app shape.
            return apps
        return grouped

    def index(self, request, extra_context=None):
        extra_context = {**(extra_context or {}), **self._dashboard(request)}
        return super().index(request, extra_context)

    def _dashboard(self, request):
        """Counts, recent posts and shortcuts for the home page."""
        from blog.models import BlogPost
        from projects.models import Project
        from django.contrib.admin.models import LogEntry

        def url(name, *args):
            try:
                return reverse(f'{self.name}:{name}', args=args)
            except NoReverseMatch:
                return ''

        posts = BlogPost.objects.order_by('-created_date')
        return {
            'dash': {
                'posts_published': posts.filter(published=True).count(),
                'posts_draft': posts.filter(published=False).count(),
                'projects': Project.objects.count(),
                'recent_posts': [
                    {'post': p, 'url': url('blog_blogpost_change', p.pk)} for p in posts[:6]
                ],
                'new_post_url': url('blog_blogpost_add'),
                'posts_url': url('blog_blogpost_changelist'),
                'drafts_url': url('blog_blogpost_changelist') + '?published__exact=0',
                'projects_url': url('projects_softwareproject_changelist'),
                'resume_url': url('resume_resume_changelist'),
                'site_config_url': url('home_siteconfiguration_changelist'),
                'recent_actions': LogEntry.objects.filter(user=request.user)
                                                  .select_related('content_type')[:8],
            }
        }
