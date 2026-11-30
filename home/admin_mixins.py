"""Shared admin behaviour."""
from django.utils.html import format_html
from django.shortcuts import redirect
from django.urls import reverse


class SingletonAdminMixin:
    """For models with a single row (Site Configuration, Resume): the list
    page goes straight to that row's form, or to the add form if there's none.
    """

    def changelist_view(self, request, extra_context=None):
        obj = self.model.objects.first()
        opts = self.model._meta
        if obj is None:
            return redirect(reverse(f'admin:{opts.app_label}_{opts.model_name}_add'))
        return redirect(reverse(f'admin:{opts.app_label}_{opts.model_name}_change', args=[obj.pk]))

    def has_add_permission(self, request):
        return not self.model.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


class TranslationStatusMixin:
    """For list pages with a ``translated`` column (translation_pill): the
    column only shows while a language besides English is switched on."""

    def get_list_display(self, request):
        from home import languages
        columns = list(super().get_list_display(request))
        if 'translated' in columns and not languages.optional_enabled():
            columns.remove('translated')
        return columns


def translation_pill(obj, fields):
    """A list column: whether ``fields`` are filled in every language that's
    switched on besides English."""
    from home import languages
    codes = languages.optional_enabled()
    total = len(fields) * len(codes)
    missing = sum(
        1 for code in codes for f in fields
        if not (getattr(obj, f'{f}_{code}', '') or '').strip()
    )
    if not missing:
        return format_html('<span class="admin-pill admin-pill-ok">Translated</span>')
    if missing == total:
        return format_html('<span class="admin-pill admin-pill-warn">Missing</span>')
    return format_html('<span class="admin-pill admin-pill-warn">Partly</span>')
