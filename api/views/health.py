from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from config.middleware import database_is_up


@api_view(["GET"])
@permission_classes([AllowAny])
# Deliberately unthrottled: an uptime monitor calls it on a schedule, forever; throttling it would report the API as
# down exactly when it is fine.
@throttle_classes([])
def health_check(request):
    """200 when the database answers ``SELECT 1``, 503 when it doesn't. The uptime monitor's address."""
    if database_is_up():
        return Response({"status": "ok", "service": "punchnotes-api"})
    return Response({"status": "error", "service": "punchnotes-api", "database": "unreachable"}, status=503)
