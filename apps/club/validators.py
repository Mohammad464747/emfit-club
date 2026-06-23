from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def validate_image_upload(upload):
    if upload.size > settings.MAX_UPLOAD_SIZE:
        raise ValidationError(_("Image is too large."))
    if not getattr(upload, "content_type", "").startswith("image/"):
        raise ValidationError(_("Only image files are allowed."))
    filename = upload.name.lower()
    if not any(filename.endswith(extension) for extension in ALLOWED_IMAGE_EXTENSIONS):
        raise ValidationError(_("Unsupported image extension."))
