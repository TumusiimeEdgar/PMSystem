from django.apps import AppConfig


class PrisonerManagementSystemConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'prisonerManagementSystem'

    def ready(self):
        from . import signals
