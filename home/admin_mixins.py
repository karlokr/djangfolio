"""Shared admin behaviour."""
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
