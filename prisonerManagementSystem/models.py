import re
from datetime import date
from django.conf import settings
from django.core.validators import MinLengthValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Ward(models.Model):
    ward_id = models.AutoField(primary_key=True)
    ward_name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['ward_name']

    def __str__(self):
        return self.ward_name


class Offence(models.Model):
    offence_id = models.AutoField(primary_key=True)
    offence = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['offence']

    def __str__(self):
        return self.offence


class About(models.Model):
    title = models.CharField(max_length=200, default="About Uganda Prisons Service")
    about_text = models.TextField(
        help_text="Main about message (supports line breaks)"
    )
    challenges_title = models.CharField(
        max_length=200,
        default="Challenges and Reforms (1958–1988)",
    )
    challenges_text = models.TextField(
        blank=True,
        help_text="Challenges and reforms content",
    )
    modern_era_title = models.CharField(
        max_length=200,
        default="Modern Era and Transformation (1988–Present)",
    )
    modern_era_text = models.TextField(
        blank=True,
        help_text="Modern era and transformation content",
    )
    vision = models.TextField(blank=True)
    mission = models.TextField(blank=True)
    goal = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "About Page"
        verbose_name_plural = "About Page"

    def __str__(self):
        return self.title


class AboutStatistics(models.Model):
    about = models.OneToOneField(
        About,
        on_delete=models.CASCADE,
        related_name="statistics",
    )
    prison_units = models.PositiveIntegerField(default=266)
    regional_administration = models.PositiveIntegerField(default=19)
    academy_training_school = models.PositiveIntegerField(default=3333)
    district_administrative_units = models.PositiveIntegerField(default=43)

    uniformed_percent = models.DecimalField(
        max_digits=5, decimal_places=1, default=96.4
    )
    non_uniformed_percent = models.DecimalField(
        max_digits=5, decimal_places=1, default=3.6
    )
    male_percent = models.DecimalField(
        max_digits=5, decimal_places=1, default=70.3
    )
    female_percent = models.DecimalField(
        max_digits=5, decimal_places=1, default=29.7
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "About Statistics"
        verbose_name_plural = "About Statistics"

    def __str__(self):
        return f"Statistics for {self.about.title}"


class Contact(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50)
    email = models.EmailField()
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'New Message From {self.name} - {self.subject}'


class Prison(models.Model):
    prison_name = models.CharField(max_length=100, unique=True)
    address = models.CharField(max_length=255, blank=True)
    telephone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        permissions = [
            ("view_dashboard", "Can access the management dashboard"),
            ("manage_station", "Can configure the operational station"),
            ("manage_staff", "Can manage staff accounts and roles"),
            ("view_reports", "Can view reports and activity"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['is_default'],
                condition=Q(is_default=True),
                name='only_one_default_prison'
            )
        ]

    def __str__(self):
        return self.prison_name


class SoftDeleteQuerySet(models.QuerySet):
    def delete(self):
        return super().update(deleted_at=timezone.now())

    def hard_delete(self):
        return super().delete()

    def alive(self):
        return self.filter(deleted_at__isnull=True)

    def dead(self):
        return self.filter(deleted_at__isnull=False)


class SoftDeleteManager(models.Manager):
    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db).filter(
            deleted_at__isnull=True
        )


class SoftDeleteModel(models.Model):
    deleted_at = models.DateTimeField(null=True, blank=True, db_index=True)

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False, hard=False):
        if hard:
            return super().delete(using=using, keep_parents=keep_parents)
        self.deleted_at = timezone.now()
        self.save(update_fields=["deleted_at"])
        return (1, {self._meta.label: 1})

    def restore(self):
        self.deleted_at = None
        self.save(update_fields=["deleted_at"])


class _PrisonerBase(SoftDeleteModel):
    GENDER_CHOICES = [('Male', 'Male'), ('Female', 'Female')]

    prs_id = models.AutoField(primary_key=True)
    prisoner_number = models.CharField(max_length=15, unique=True, validators=[MinLengthValidator(3)],
                                       help_text="Prisoner number must end with C for Convicts",)
    name = models.CharField(max_length=100, help_text="Enter Full name of the Convict")
    son_of = models.CharField(max_length=100, help_text="Parent/Guardian's Name")
    gender = models.CharField(max_length=6, choices=GENDER_CHOICES, default='Male')
    date_of_admission = models.DateField(default=date.today)
    court = models.CharField(max_length=20, help_text="Name of Court received from")
    offence = models.ForeignKey(Offence, on_delete=models.PROTECT, related_name='%(class)s_set', help_text="Select Offence Registered Earlier")
    next_of_kin_name = models.CharField(max_length=100, null=True, blank=True, help_text="Full Name")
    relationship = models.CharField(max_length=100, null=True, blank=True, help_text="Relationship with the next of kin")
    telephone = models.CharField(max_length=13, null=True, blank=True, help_text="N-O-K phone number")
    district = models.CharField(max_length=100, null=True, blank=True, help_text="Prisoner's district of origin")
    subcounty = models.CharField(max_length=100, null=True, blank=True, help_text="Prisoner's subcounty of origin")
    village = models.CharField(max_length=100, null=True, blank=True, help_text="Prisoner's village of origin")
    parish = models.CharField(max_length=100, null=True, blank=True, help_text="Prisoner's parish of origin")
    nin = models.CharField(max_length=14, null=True, blank=True, db_index=True,
                           help_text="National Identification Number", )
    date_of_birth = models.DateField(null=True, blank=True)
    age_on_admission = models.IntegerField(null=True, blank=True)
    place_of_residence = models.CharField(max_length=255, null=True, blank=True, help_text="Prisoner's place of residence")
    nationality = models.CharField(max_length=100, null=True, blank=True, help_text="Country of origin")
    tribe = models.CharField(max_length=100, null=True, blank=True)
    color_of_hair = models.CharField(max_length=100, null=True, blank=True)
    religion = models.CharField(max_length=100, null=True, blank=True)
    marital_status = models.CharField(max_length=100, null=True, blank=True)
    occupation = models.CharField(max_length=100, null=True, blank=True)
    level_of_education = models.CharField(max_length=100, null=True, blank=True)
    ward_allocated = models.ForeignKey(Ward, on_delete=models.PROTECT, related_name='%(class)s_set', help_text="Select Ward")
    prison = models.ForeignKey(Prison, on_delete=models.PROTECT, null=True, blank=True, related_name='%(class)s_set')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.date_of_birth and self.date_of_admission:
            dob = self.date_of_birth
            doa = self.date_of_admission
            self.age_on_admission = (
                    doa.year - dob.year
                    - ((doa.month, doa.day) < (dob.month, dob.day))
            )
        super().save(*args, **kwargs)

    @property
    def is_released(self):
        return hasattr(self, "release_record")

    def __str__(self):
        return f'Prisoner No. {self.prisoner_number} - {self.name} admitted successfully'


class Convict(_PrisonerBase):
    sentence = models.CharField(max_length=255, help_text="eg. 1 year and 2 months imprisonment")
    epd = models.DateField(null=True, blank=True)
    lpd = models.DateField(null=True, blank=True)

    @property
    def prisoner_status(self):
        if self.is_released:
            return "Released"
        if self.epd and self.epd <= date.today():
            return "Due for Release"
        return "Active"


class Remand(_PrisonerBase):
    next_court_date = models.DateField(null=True, blank=True)

    @property
    def remand_status(self):
        if not self.next_court_date:
            return "No court date scheduled"

        if self.next_court_date >= date.today():
            return f"Pending Hearing on {self.next_court_date}"
        else:
            return f"Session Skipped on {self.next_court_date}"


class PrisonerEvent(models.Model):
    ACTION_CHOICES = [
        ("created", "Created"),
        ("updated", "Updated"),
        ("deleted", "Soft-deleted"),
        ("restored", "Restored"),
        ("released", "Released"),
        ("discharged", "Discharged"),
        ("transferred", "Transferred"),
        ("photo_added", "Photo added"),
        ("marking_added", "Body marking added"),
        ("punishment_added", "Punishment added"),
        ("visitation_added", "Visitation added"),
        ("fingerprint_added", "Fingerprint added"),
    ]
    PRISONER_TYPE_CHOICES = [
        ("convict", "Convict"),
        ("remand", "Remand"),
    ]

    event_id = models.AutoField(primary_key=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    action = models.CharField(max_length=30, choices=ACTION_CHOICES, db_index=True)
    prisoner_type = models.CharField(max_length=10, choices=PRISONER_TYPE_CHOICES, db_index=True)
    prisoner_id = models.IntegerField(db_index=True)
    prisoner_number = models.CharField(max_length=15, db_index=True)
    prisoner_name = models.CharField(max_length=100, blank=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="pms_events",
    )
    description = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("-timestamp",)
        indexes = [
            models.Index(fields=["prisoner_type", "prisoner_id"]),
            models.Index(fields=["action", "timestamp"]),
        ]

    def __str__(self):
        return f"[{self.timestamp:%Y-%m-%d %H:%M}] {self.action} {self.prisoner_number}"


class Release(models.Model):
    RELEASE_TYPE_CHOICES = [
        ("sentence_completed", "Sentence Completed"),
        ("court_order", "Court Order / Acquittal"),
        ("bail", "Bail / Bond"),
        ("transfer", "Transferred"),
        ("death", "Deceased"),
    ]

    release_id = models.AutoField(primary_key=True)
    convict = models.OneToOneField(
        Convict, on_delete=models.PROTECT, related_name="release_record"
    )
    release_date = models.DateField(default=date.today)
    release_type = models.CharField(
        max_length=30, choices=RELEASE_TYPE_CHOICES, default="sentence_completed"
    )
    released_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="releases_performed",
    )
    witness_name = models.CharField(max_length=100, blank=True)
    witness_contact = models.CharField(max_length=30, blank=True)
    next_of_kin_notified = models.BooleanField(default=False)
    properties_returned = models.TextField(blank=True)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-release_date",)

    def __str__(self):
        return f"Release {self.convict.prisoner_number} on {self.release_date}"


class RemandDischarge(models.Model):
    DISCHARGE_TYPE_CHOICES = [
        ("m_court_session", "Magistrate G1 Court"),
        ("cm_court_session", "Chief Magistrate Court"),
        ("h_court_session", "High Court"),
        ("ca_court_session", "Court Of Appeal"),
        ("civil_court_session", "Civil Court"),
        ("pw", "Court On Production Warrant"),
        ("court_acquittal", "Court Acquittal"),
        ("other", "Other"),
    ]

    discharge_id = models.AutoField(primary_key=True)
    remand = models.OneToOneField(
        Remand, on_delete=models.PROTECT, related_name="discharge_record"
    )
    discharge_date = models.DateField(default=date.today)
    discharge_type = models.CharField(
        max_length=30, choices=DISCHARGE_TYPE_CHOICES, default="Magistrate Court (G1)"
    )
    court = models.CharField(max_length=200)
    discharged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="remand_discharges_performed",
    )
    witness_name = models.CharField(max_length=100, blank=True)
    witness_contact = models.CharField(max_length=30, blank=True)
    next_of_kin_notified = models.BooleanField(default=False)
    properties_returned = models.TextField(blank=True)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-discharge_date",)

    def __str__(self):
        return f"Discharge {self.remand.prisoner_number} on {self.discharge_date}"


def prisoner_photo_upload_to(instance, filename):
    safe_num = re.sub(r"[^A-Za-z0-9_-]", "_", str(instance.prisoner_number))
    return f"photos/{safe_num}/{filename}"


class PrisonerPhoto(SoftDeleteModel):
    PHOTO_TYPE_CHOICES = [
        ("face", "Face"),
        ("full_body", "Full Body"),
        ("marking", "Body Marking"),
        ("other", "Other"),
    ]
    PRISONER_TYPE_CHOICES = [
        ("convict", "Convict"),
        ("remand", "Remand"),
    ]

    photo_id = models.AutoField(primary_key=True)
    prisoner_type = models.CharField(
        max_length=10,
        choices=PRISONER_TYPE_CHOICES,
        db_index=True,
    )
    prisoner_id = models.IntegerField(db_index=True)
    prisoner_number = models.CharField(max_length=15, db_index=True)
    convict = models.ForeignKey(
        "Convict",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="photos",
    )
    remand = models.ForeignKey(
        "Remand",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="photos",
    )

    image = models.ImageField(upload_to=prisoner_photo_upload_to)
    caption = models.CharField(max_length=200, blank=True)
    photo_type = models.CharField(
        max_length=20, choices=PHOTO_TYPE_CHOICES, default="face"
    )
    is_primary = models.BooleanField(default=False)

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-is_primary", "-uploaded_at")
        indexes = [
            models.Index(fields=["prisoner_type", "prisoner_id"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["prisoner_type", "prisoner_id", "is_primary"],
                condition=Q(is_primary=True),
                name="unique_primary_photo_per_prisoner",
            ),
            models.CheckConstraint(
                condition=Q(convict__isnull=True) | Q(remand__isnull=True),
                name="photo_has_at_most_one_prisoner",
            ),
        ]

    def __str__(self):
        return f"{self.prisoner_number} ({self.photo_type})"


class BodyMarking(SoftDeleteModel):
    BODY_PART_CHOICES = [
        ("head", "Head"), ("face", "Face"), ("neck", "Neck"),
        ("left_arm", "Left Arm"), ("right_arm", "Right Arm"),
        ("left_hand", "Left Hand"), ("right_hand", "Right Hand"),
        ("chest", "Chest"), ("abdomen", "Abdomen"), ("back", "Back"),
        ("left_leg", "Left Leg"), ("right_leg", "Right Leg"),
        ("left_foot", "Left Foot"), ("right_foot", "Right Foot"),
        ("other", "Other"),
    ]
    MARKING_TYPE_CHOICES = [
        ("scar", "Scar"),
        ("tattoo", "Tattoo"),
        ("birthmark", "Birthmark"),
        ("mole", "Mole"),
        ("wound", "Wound"),
        ("amputation", "Amputation"),
        ("deformity", "Deformity"),
        ("other", "Other"),
    ]
    PRISONER_TYPE_CHOICES = [
        ("convict", "Convict"),
        ("remand", "Remand"),
    ]

    marking_id = models.AutoField(primary_key=True)
    prisoner_type = models.CharField(
        max_length=10,
        choices=PRISONER_TYPE_CHOICES,
        db_index=True,
    )
    prisoner_id = models.IntegerField(db_index=True)
    prisoner_number = models.CharField(max_length=15, db_index=True)
    convict = models.ForeignKey(
        "Convict",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="body_markings",
    )
    remand = models.ForeignKey(
        "Remand",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="body_markings",
    )

    body_part = models.CharField(
        max_length=20, choices=BODY_PART_CHOICES, db_index=True
    )
    marking_type = models.CharField(
        max_length=20, choices=MARKING_TYPE_CHOICES, db_index=True
    )
    description = models.CharField(max_length=255)
    size_cm = models.CharField(max_length=30, blank=True)
    photo = models.ImageField(
        upload_to=prisoner_photo_upload_to,
        null=True, blank=True,
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("body_part", "marking_type")
        indexes = [
            models.Index(fields=["prisoner_type", "prisoner_id"]),
            models.Index(fields=["body_part", "marking_type"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(convict__isnull=True) | Q(remand__isnull=True),
                name="marking_has_at_most_one_prisoner",
            ),
        ]

    def __str__(self):
        return (
            f"{self.prisoner_number} — "
            f"{self.get_marking_type_display()} on "
            f"{self.get_body_part_display()}"
        )


# class FingerprintRecord(models.Model):
#     FINGER_CHOICES = [
#         ("left_thumb", "Left thumb"),
#         ("left_index", "Left index"),
#         ("left_middle", "Left middle"),
#         ("left_ring", "Left ring"),
#         ("left_little", "Left little"),
#         ("right_thumb", "Right thumb"),
#         ("right_index", "Right index"),
#         ("right_middle", "Right middle"),
#         ("right_ring", "Right ring"),
#         ("right_little", "Right little"),
#         ("all", "All fingers (template)"),
#     ]
#
#     fp_id = models.AutoField(primary_key=True)
#     prisoner_type = models.CharField(
#         max_length=10,
#         choices=[("convict", "Convict"), ("remand", "Remand")],
#         db_index=True,
#     )
#     prisoner_id = models.IntegerField(db_index=True)
#     prisoner_number = models.CharField(max_length=10, db_index=True)
#
#     finger = models.CharField(max_length=20, choices=FINGER_CHOICES)
#     template_hash = models.CharField(
#         max_length=255,
#         unique=True,
#         help_text="Must be unique across all records",
#     )
#     afis_id = models.CharField(
#         max_length=100, blank=True,
#         help_text="ID from external AFIS system",
#     )
#     captured_by = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         on_delete=models.SET_NULL,
#         null=True, blank=True,
#     )
#     captured_at = models.DateTimeField(auto_now_add=True)
#
#     class Meta:
#         ordering = ("-captured_at",)
#         indexes = [
#             models.Index(fields=["prisoner_type", "prisoner_id"]),
#             models.Index(fields=["template_hash"]),
#         ]
#
#     def __str__(self):
#         return f"{self.prisoner_number} — {self.finger}"

class Punishment(SoftDeleteModel):
    class PunishmentType(models.TextChoices):
        WARNING = "warning", "Verbal / Written Warning"
        SOLITARY = "solitary", "Solitary Confinement"
        LOSS_PRIVILEGES = "loss_privileges", "Loss of Privileges"
        EXTRA_DUTY = "extra_duty", "Extra Duty / Labour"
        FORFEIT_EARNINGS = "forfeit_earnings", "Forfeiture of Earnings"
        OTHER = "other", "Other"

    class Severity(models.TextChoices):
        MINOR = "minor", "Minor"
        MODERATE = "moderate", "Moderate"
        SEVERE = "severe", "Severe"

    punishment_id = models.AutoField(primary_key=True)
    convict = models.ForeignKey(
        "Convict", null=True, blank=True, on_delete=models.PROTECT,
        related_name="punishments",
    )
    remand = models.ForeignKey(
        "Remand", null=True, blank=True, on_delete=models.PROTECT,
        related_name="punishments",
    )
    punishment_type = models.CharField(max_length=30, choices=PunishmentType.choices)
    severity = models.CharField(
        max_length=20, choices=Severity.choices, default=Severity.MINOR,
    )
    details = models.TextField()
    duration_days = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Optional duration in days (for confinement, extra duty, etc.).",
    )
    given_by = models.CharField(max_length=150)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="punishments_recorded",
    )
    created_at = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(convict__isnull=False, remand__isnull=True)
                    | Q(convict__isnull=True, remand__isnull=False)
                ),
                name="punishment_has_exactly_one_prisoner",
            ),
        ]
        indexes = [
            models.Index(fields=["convict", "-created_at"]),
            models.Index(fields=["remand", "-created_at"]),
            models.Index(fields=["punishment_type"]),
        ]

    def __str__(self):
        target = self.convict or self.remand
        return f"{self.get_punishment_type_display()} — {target}"


class Visitation(SoftDeleteModel):
    class Relationship(models.TextChoices):
        SPOUSE = "spouse", "Spouse"
        PARENT = "parent", "Parent"
        CHILD = "child", "Child"
        SIBLING = "sibling", "Sibling"
        RELATIVE = "relative", "Other Relative"
        LAWYER = "lawyer", "Lawyer / Legal Counsel"
        FRIEND = "friend", "Friend"
        OFFICIAL = "official", "Official / NGO"
        OTHER = "other", "Other"

    visitation_id = models.AutoField(primary_key=True)
    convict = models.ForeignKey(
        "Convict", null=True, blank=True, on_delete=models.PROTECT,
        related_name="visitations",
    )
    remand = models.ForeignKey(
        "Remand", null=True, blank=True, on_delete=models.PROTECT,
        related_name="visitations",
    )
    visitor_name = models.CharField(max_length=150)
    relationship = models.CharField(
        max_length=20, choices=Relationship.choices, default=Relationship.OTHER
    )
    visitor_nin = models.CharField(max_length=40, blank=True, null=True)
    visitor_phone = models.CharField(max_length=40, blank=True, null=True)
    visitor_address = models.TextField(blank=True, null=True)
    purpose = models.CharField(max_length=255, blank=True, default="")
    visit_date = models.DateField(default=timezone.localdate)
    in_time = models.TimeField(null=True, blank=True)
    out_time = models.TimeField(null=True, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="visitations_recorded",
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-visit_date", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(convict__isnull=False, remand__isnull=True)
                    | Q(convict__isnull=True, remand__isnull=False)
                ),
                name="visitation_has_exactly_one_prisoner",
            ),
        ]
        indexes = [
            models.Index(fields=["convict", "-visit_date"]),
            models.Index(fields=["remand", "-visit_date"]),
            models.Index(fields=["visit_date"]),
        ]

    def __str__(self):
        target = self.convict or self.remand
        return f"{self.visitor_name} → {target}"
