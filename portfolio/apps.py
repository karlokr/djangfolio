from django.contrib.admin.apps import AdminConfig


class PortfolioAdminConfig(AdminConfig):
    """Django's admin app, using this site's AdminSite as the default."""
    default_site = 'portfolio.admin_site.PortfolioAdminSite'
