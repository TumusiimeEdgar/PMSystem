from django.apps import AppConfig
from django.db.models.signals import post_migrate


class PrisonerManagementSystemConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'prisonerManagementSystem'

    def ready(self):
        import prisonerManagementSystem.signals  # noqa: F401

        def provision_role_groups(sender, **kwargs):
            from prisonerManagementSystem.permissions import ensure_role_groups

            ensure_role_groups()

        post_migrate.connect(
            provision_role_groups,
            sender=self,
            dispatch_uid="prisoner_management_system.provision_role_groups",
        )
