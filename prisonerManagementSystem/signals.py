import threading
from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver

from prisonerManagementSystem.models import (
    Convict, Remand, Release, BodyMarking, PrisonerPhoto,
    PrisonerEvent, # FingerprintRecord,
)

_thread_locals = threading.local()


def set_current_user(user):
    _thread_locals.user = user


def get_current_user():
    return getattr(_thread_locals, "user", None)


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
        prisoner_name=getattr(instance, "name", ""),
        user=get_current_user(),
        description=description,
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
    _log(instance, "deleted", description="Hard-deleted (should not happen — soft-delete preferred)")


@receiver(post_save, sender=Release)
def log_release_created(sender, instance, created, **kwargs):
    if created:
        PrisonerEvent.objects.create(
            action="released",
            prisoner_type="convict",
            prisoner_id=instance.convict.prs_id,
            prisoner_number=instance.convict.prisoner_number,
            prisoner_name=instance.convict.name,
            user=instance.released_by,
            description=f"Released on {instance.release_date} via {instance.get_release_type_display()}",
            metadata={
                "release_id": instance.release_id,
                "authority": instance.authority,
                "release_type": instance.release_type,
            },
        )


@receiver(post_save, sender=PrisonerPhoto)
def log_photo_added(sender, instance, created, **kwargs):
    if created:
        PrisonerEvent.objects.create(
            action="photo_added",
            prisoner_type=instance.prisoner_type,
            prisoner_id=instance.prisoner_id,
            prisoner_number=instance.prisoner_number,
            user=instance.uploaded_by or get_current_user(),
            description=f"Photo added ({instance.photo_type})",
        )


@receiver(post_save, sender=BodyMarking)
def log_marking_added(sender, instance, created, **kwargs):
    if created:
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