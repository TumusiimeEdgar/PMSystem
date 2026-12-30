from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from .models import (
    About,
    AboutStatistics,
    BodyMarking,
    Contact,
    Convict,
    Offence,
    Prison,
    PrisonerEvent,
    PrisonerPhoto,
    Punishment,
    Release,
    Remand,
    RemandDischarge,
    Visitation,
    Ward,
)

ROLE_GROUPS = ("Administrator", "Officer", "Clerk", "Viewer")
APP_MODELS = (
    About,
    AboutStatistics,
    BodyMarking,
    Contact,
    Convict,
    Offence,
    Prison,
    PrisonerEvent,
    PrisonerPhoto,
    Punishment,
    Release,
    Remand,
    RemandDischarge,
    Visitation,
    Ward,
)


def _permissions_for(model, actions):
    content_type = ContentType.objects.get_for_model(model)
    return Permission.objects.filter(
        content_type=content_type,
        codename__in=[f"{action}_{model._meta.model_name}" for action in actions],
    )


def ensure_role_groups():
    groups = {}
    for name in ROLE_GROUPS:
        groups[name], _ = Group.objects.get_or_create(name=name)

    all_permissions = []
    for model in APP_MODELS:
        actions = ("add", "change", "view")
        if model not in (PrisonerEvent,):
            actions += ("delete",)
        all_permissions.extend(_permissions_for(model, actions))
    groups["Administrator"].permissions.set(all_permissions)

    role_permissions = {
        "Officer": {
            Convict: ("add", "change", "view"),
            Remand: ("add", "change", "view"),
            Offence: ("view",),
            Ward: ("view",),
            PrisonerEvent: ("view",),
            PrisonerPhoto: ("add", "view"),
            BodyMarking: ("add", "view"),
            Release: ("add", "view"),
            RemandDischarge: ("add", "view"),
            Punishment: ("add", "change", "view"),
            Visitation: ("add", "change", "view"),
        },
        "Clerk": {
            Convict: ("change", "view"),
            Remand: ("change", "view"),
            Offence: ("view",),
            Ward: ("view",),
            PrisonerEvent: ("view",),
            PrisonerPhoto: ("view",),
            BodyMarking: ("view",),
            Release: ("view",),
            RemandDischarge: ("view",),
            Punishment: ("view",),
            Visitation: ("view",),
        },
        "Viewer": {model: ("view",) for model in APP_MODELS},
    }
    for role, model_actions in role_permissions.items():
        permissions = []
        for model, actions in model_actions.items():
            permissions.extend(_permissions_for(model, actions))
        groups[role].permissions.set(permissions)

    dashboard_perms = list(Permission.objects.filter(
        content_type__app_label="prisonerManagementSystem",
        content_type__model="prison",
        codename__in=["view_dashboard", "view_reports"],
    ))

    for role in ROLE_GROUPS:
        groups[role].permissions.add(*dashboard_perms)
        groups[role].save()

    groups["Administrator"].permissions.add(
        *Permission.objects.filter(
            content_type__app_label="prisonerManagementSystem",
            content_type__model="prison",
            codename__in=["manage_staff", "manage_station"],
        )
    )
    groups["Administrator"].save()
    return groups
