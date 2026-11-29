from importlib import import_module

from django.apps import AppConfig


class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'
    verbose_name= 'جدول ها'

    def ready(self):
        # background-tasks 1.2.5 skips AppConfig paths during autodiscovery.
        # Register only; importing this module must never enqueue or execute jobs.
        if self.apps.is_installed('background_task'):
            import_module('api.tasks')
