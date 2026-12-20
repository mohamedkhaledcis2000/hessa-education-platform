from django.conf import settings
from django.core.exceptions import ValidationError

# Magic bytes for the file types we accept. Checking content, not only the
# extension, stops a script renamed to .pdf from being stored and served.
SIGNATURES = {
    "pdf": [b"%PDF"],
    "png": [b"\x89PNG"],
    "jpg": [b"\xff\xd8\xff"],
    "jpeg": [b"\xff\xd8\xff"],
    "webp": [b"RIFF"],
    "doc": [b"\xd0\xcf\x11\xe0"],
    "docx": [b"PK\x03\x04"],
    "mp3": [b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"],
    "m4a": [b"\x00\x00\x00"],
}
IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def _check(file, allowed):
    name = getattr(file, "name", "") or ""
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in allowed:
        raise ValidationError(f"File type .{ext or '?'} is not allowed.")
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if file.size > max_bytes:
        raise ValidationError(f"File is larger than {settings.MAX_UPLOAD_MB} MB.")
    pos = file.tell() if hasattr(file, "tell") else 0
    file.seek(0)
    head = file.read(16)
    file.seek(pos)
    if not any(head.startswith(sig) for sig in SIGNATURES.get(ext, [])):
        raise ValidationError("File content does not match its extension.")


def validate_upload(file):
    _check(file, set(settings.ALLOWED_UPLOAD_EXTENSIONS))


def validate_image_upload(file):
    _check(file, IMAGE_EXTENSIONS)
