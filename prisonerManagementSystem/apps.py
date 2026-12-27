from django.apps import AppConfig


class PrisonerManagementSystemConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'prisonerManagementSystem'

def ready(self):
    import prisonerManagementSystem.signals  # noqa: F401

def happiness():
    return "You"











