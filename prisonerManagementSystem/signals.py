import threading

from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from prisonerManagementSystem.models import (
    Convict, Remand, Release, RemandDischarge, BodyMarking, PrisonerPhoto,
    PrisonerEvent,
)

_thread_locals = threading.local()


def set_current_user(user):
    _thread_locals.user = user


def get_current_user():
    user = getattr(_thread_locals, "user", None)
    if user is not None and not getattr(user, "is_authenticated", False):
        return None
    return user


def _prisoner_info(instance):
    if isinstance(instance, Convict):
        prisoner_type = "convict"
    elif isinstance(instance, Remand):
        prisoner_type = "remand"
    else:
        return None, None, None
    return prisoner_type, instance.prs_id, instance.prisoner_number


def _log(instance, action, description="", metadata=None):
    prisoner_type, pid, prisoner_num = _prisoner_info(instance)
    if not prisoner_type:
        return
    PrisonerEvent.objects.create(
        action=action,
        prisoner_type=prisoner_type,
        prisoner_id=pid,
        prisoner_number=prisoner_num,
        prisoner_name=getattr(instance, "name", "") or "",
        user=get_current_user(),
        description=description or "",
        metadata=metadata or {},
    )


@receiver(post_save, sender=Convict)
@receiver(post_save, sender=Remand)
def log_prisoner_saved(sender, instance, created, **kwargs):
    if created:
        _log(instance, "created", description=f"{instance.name} admitted")
    else:
        _log(instance, "updated", description="Record updated")


@receiver(post_delete, sender=Convict)
@receiver(post_delete, sender=Remand)
def log_prisoner_deleted(sender, instance, **kwargs):
    _log(
        instance,
        "deleted",
        description="Hard-deleted (should not happen — soft-delete preferred)",
    )


@receiver(post_save, sender=Release)
def log_release_created(sender, instance, created, **kwargs):
    if not created:
        return
    convict = getattr(instance, "convict", None)
    if convict is None:
        return
    PrisonerEvent.objects.create(
        action="released",
        prisoner_type="convict",
        prisoner_id=convict.prs_id,
        prisoner_number=convict.prisoner_number,
        prisoner_name=convict.name or "",
        user=instance.released_by,
        description=(
            f"Released on {instance.release_date} via "
            f"{instance.get_release_type_display()}"
        ),
        metadata={
            "release_id": instance.release_id,
            "release_type": instance.release_type,
        },
    )


@receiver(post_save, sender=RemandDischarge)
def log_remand_discharged(sender, instance, created, **kwargs):
    if not created:
        return
    remand = getattr(instance, "remand", None)
    if remand is None:
        return
    PrisonerEvent.objects.create(
        action="discharged",
        prisoner_type="remand",
        prisoner_id=remand.prs_id,
        prisoner_number=remand.prisoner_number,
        prisoner_name=remand.name or "",
        user=instance.discharged_by,
        description=(
            f"Discharged on {instance.discharge_date} via "
            f"{instance.get_discharge_type_display()} at {instance.court}"
        ),
        metadata={
            "discharge_id": instance.discharge_id,
            "discharge_type": instance.discharge_type,
            "court": instance.court,
        },
    )


@receiver(post_save, sender=PrisonerPhoto)
def log_photo_added(sender, instance, created, **kwargs):
    if not created:
        return
    PrisonerEvent.objects.create(
        action="photo_added",
        prisoner_type=instance.prisoner_type,
        prisoner_id=instance.prisoner_id,
        prisoner_number=instance.prisoner_number,
        user=instance.uploaded_by or get_current_user(),
        description=f"Photo added ({instance.get_photo_type_display()})",
    )


@receiver(post_save, sender=BodyMarking)
def log_marking_added(sender, instance, created, **kwargs):
    if not created:
        return
    PrisonerEvent.objects.create(
        action="marking_added",
        prisoner_type=instance.prisoner_type,
        prisoner_id=instance.prisoner_id,
        prisoner_number=instance.prisoner_number,
        user=instance.recorded_by or get_current_user(),
        description=str(instance),
    )

# @receiver(post_save, sender=FingerprintRecord)
# def log_fingerprint_added(sender, instance, created, **kwargs):
#     if created:
#         PrisonerEvent.objects.create(
#             action="fingerprint_added",
#             prisoner_type=instance.prisoner_type,
#             prisoner_id=instance.prisoner_id,
#             prisoner_number=instance.prisoner_number,
#             user=instance.captured_by or get_current_user(),
#             description=f"Fingerprint captured: {instance.get_finger_display()}",
#         )
