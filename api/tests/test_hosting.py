"""The OVH server's pieces: the deploy health check, /api/health/, Cloudflare's client address, and /media/."""

from unittest import mock

import pytest
from django.http import HttpResponse
from django.test import Client, RequestFactory, override_settings
from rest_framework.throttling import AnonRateThrottle

from config.checks import check_cloudflare_client
from config.middleware import CloudflareClientMiddleware, UpCheckMiddleware

CLOUDFLARE = "config.middleware.CloudflareClientMiddleware"
SESSIONS = "django.contrib.sessions.middleware.SessionMiddleware"
NO_DATABASE = mock.patch("config.middleware.connection.cursor", side_effect=RuntimeError("no database"))


def _up(request):
    return UpCheckMiddleware(lambda request: HttpResponse("from the view", status=404))(request)


# --- /up ---------------------------------------------------------------------


@pytest.mark.django_db
def test_up_answers_ok_whatever_the_host():
    """kamal-proxy calls the container by its address, a Host that ALLOWED_HOSTS never names."""
    response = _up(RequestFactory().get("/up", HTTP_HOST="172.18.0.5:8000"))
    assert response.status_code == 200
    assert response.content == b"ok\n"


@pytest.mark.django_db
def test_up_through_the_whole_stack_skips_the_host_check_and_the_https_redirect():
    response = Client().get("/up", HTTP_HOST="172.18.0.5:8000")
    assert response.status_code == 200


def test_up_answers_503_when_the_database_is_unreachable():
    with NO_DATABASE:
        response = _up(RequestFactory().get("/up"))
    assert response.status_code == 503


def test_up_through_cloudflare_is_left_to_the_urlconf():
    """The public never reaches it: Cloudflare always adds CF-Connecting-IP."""
    response = _up(RequestFactory().get("/up", HTTP_CF_CONNECTING_IP="203.0.113.9"))
    assert response.content == b"from the view"


def test_other_paths_and_methods_pass_through():
    assert _up(RequestFactory().get("/up/")).content == b"from the view"
    assert _up(RequestFactory().post("/up")).content == b"from the view"


# --- /api/health/ ----------------------------------------------------------------


def _health(client=None):
    # https, as Cloudflare says it was, so SECURE_SSL_REDIRECT doesn't answer first.
    return (client or Client()).get("/api/health/", HTTP_X_FORWARDED_PROTO="https", secure=True)


@pytest.mark.django_db
def test_health_is_ok_with_the_database_up():
    response = _health()
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "punchnotes-api"}
    assert response["Cache-Control"] == "no-store"


@pytest.mark.django_db
def test_health_is_503_with_the_database_down():
    with NO_DATABASE:
        response = _health()
    assert response.status_code == 503
    assert response.json()["status"] == "error"


@pytest.mark.django_db
def test_health_is_not_throttled():
    """With the site's anonymous rate at one an hour, health still answers every time."""
    with mock.patch.object(AnonRateThrottle, "THROTTLE_RATES", {"anon": "1/hour"}):
        client = Client()
        assert [_health(client).status_code for _ in range(3)] == [200, 200, 200]


# --- CF-Connecting-IP -----------------------------------------------------------


def _address_after(**headers):
    seen = {}

    def view(request):
        seen["ident"] = AnonRateThrottle().get_ident(request)
        seen["meta"] = request.META
        return HttpResponse()

    request = RequestFactory().get("/api/killtony/episodes/", REMOTE_ADDR="172.18.0.3", **headers)
    CloudflareClientMiddleware(view)(request)
    return seen["ident"], seen["meta"]


@override_settings(TRUST_CF_CONNECTING_IP=True)
def test_trusted_header_becomes_the_address_the_throttles_read():
    ident, meta = _address_after(
        HTTP_CF_CONNECTING_IP="203.0.113.9",
        HTTP_X_FORWARDED_FOR="1.2.3.4, 203.0.113.9, 172.18.0.4",
    )
    assert ident == "203.0.113.9"
    assert meta["REMOTE_ADDR"] == meta["HTTP_X_FORWARDED_FOR"] == meta["HTTP_X_REAL_IP"] == "203.0.113.9"
    assert meta["PUNCHNOTES_CF_REMOTE_ADDR"] == "172.18.0.3"


@override_settings(TRUST_CF_CONNECTING_IP=True)
def test_padding_x_forwarded_for_cannot_mint_a_new_bucket():
    first, _ = _address_after(HTTP_CF_CONNECTING_IP="203.0.113.9", HTTP_X_FORWARDED_FOR="9.9.9.9")
    second, _ = _address_after(HTTP_CF_CONNECTING_IP="203.0.113.9", HTTP_X_FORWARDED_FOR="8.8.8.8, 7.7.7.7")
    assert first == second == "203.0.113.9"


@override_settings(TRUST_CF_CONNECTING_IP=True)
def test_an_unparseable_header_is_ignored():
    ident, _ = _address_after(HTTP_CF_CONNECTING_IP="not-an-address")
    assert ident == "172.18.0.3"


@override_settings(TRUST_CF_CONNECTING_IP=False)
def test_untrusted_the_header_changes_nothing():
    """Without Cloudflare in front, anybody can send CF-Connecting-IP."""
    ident, meta = _address_after(HTTP_CF_CONNECTING_IP="203.0.113.9")
    assert ident == "172.18.0.3"
    assert "PUNCHNOTES_CF_REMOTE_ADDR" not in meta


# --- the deploy check ----------------------------------------------------------


@override_settings(TRUST_CF_CONNECTING_IP=True)
def test_settings_as_shipped_pass_the_check():
    assert check_cloudflare_client(None) == []


@override_settings(TRUST_CF_CONNECTING_IP=True, MIDDLEWARE=[SESSIONS])
def test_trust_without_the_middleware_warns():
    assert [w.id for w in check_cloudflare_client(None)] == ["punchnotes.W001"]


@override_settings(TRUST_CF_CONNECTING_IP=True, MIDDLEWARE=[SESSIONS, CLOUDFLARE])
def test_the_middleware_after_sessions_warns():
    assert [w.id for w in check_cloudflare_client(None)] == ["punchnotes.W002"]


@override_settings(TRUST_CF_CONNECTING_IP=False, MIDDLEWARE=[])
def test_off_means_no_check():
    assert check_cloudflare_client(None) == []


# --- /media/ -------------------------------------------------------------------


def test_media_view_serves_a_file_with_a_public_cache(tmp_path, settings):
    from api.views.media import serve_media

    (tmp_path / "set-images").mkdir()
    (tmp_path / "set-images" / "a.jpg").write_bytes(b"jpeg")
    settings.MEDIA_ROOT = tmp_path
    response = serve_media(RequestFactory().get("/media/set-images/a.jpg"), "set-images/a.jpg")
    assert response.status_code == 200
    assert b"".join(response.streaming_content) == b"jpeg"
    assert response["Cache-Control"] == "public, max-age=86400"
