from django.conf import settings
from django.views.static import serve


def serve_media(request, path):
    """Public media (set images) from MEDIA_ROOT, on the OVH server only (``SERVE_MEDIA``; config/urls.py).

    On PythonAnywhere a static-files mapping serves /media/. A stored image's name doesn't change once written, so a
    day's caching lets Cloudflare's edge and next/image keep it.
    """
    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    response["Cache-Control"] = "public, max-age=86400"
    return response
