"""Admin widgets."""
from django.contrib.admin.widgets import AdminFileWidget


class ImagePreviewWidget(AdminFileWidget):
    """The admin's file input with a thumbnail of the current image, which
    also previews a newly chosen file before it's uploaded (admin_theme.js).
    """
    template_name = 'admin/widgets/image_preview.html'
