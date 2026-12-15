from django.apps import AppConfig


class ApiConfig(AppConfig):
    name = "api"

    def ready(self):
        from config import checks  # noqa: F401  (registers the site's deployment checks)
