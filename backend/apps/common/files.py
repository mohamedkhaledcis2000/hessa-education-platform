"""Uploaded files are never served from a public URL. Each file is downloaded
through an API action that first runs the normal permission and row scoping
checks (get_object), so a student can only open files they are allowed to see."""
import mimetypes

from django.http import FileResponse, Http404

INLINE_TYPES = {"application/pdf", "image/png", "image/jpeg", "image/webp", "audio/mpeg", "audio/mp4"}


def serve_file(field_file):
    if not field_file:
        raise Http404
    content_type = mimetypes.guess_type(field_file.name)[0] or "application/octet-stream"
    response = FileResponse(
        field_file.open("rb"),
        content_type=content_type,
        as_attachment=content_type not in INLINE_TYPES,
        filename=field_file.name.rsplit("/", 1)[-1],
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "default-src 'none'; img-src 'self'; media-src 'self'; style-src 'unsafe-inline'"
    response["Cache-Control"] = "private, no-store"
    return response


class DownloadPathMixin:
    """Serializer mixin: replace file URLs with the protected download path
    used by the frontend, e.g. /api/backend/submissions/5/download/file"""

    download_base = None  # e.g. "submissions"

    def to_representation(self, instance):
        data = super().to_representation(instance)
        for name, field in self.fields.items():
            if field.__class__.__name__ in ("FileField", "ImageField") and data.get(name):
                data[name] = f"/api/backend/{self.download_base}/{instance.pk}/download/{name}"
        return data
