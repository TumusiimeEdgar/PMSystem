from datetime import date
from django.core.validators import MinLengthValidator
from django.db import models
from django.db.models import Q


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


class Prison(models.Model):
    prison_name = models.CharField(max_length=100, unique=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['is_default'],
                condition=Q(is_default=True),
                name='only_one_default_prison'
            )
        ]

    def __str__(self):
        return self.prison_name


class _PrisonerBase(models.Model):
    GENDER_CHOICES = [('Male', 'Male'), ('Female', 'Female')]

    prs_id = models.AutoField(primary_key=True)
    prisoner_number = models.CharField(max_length=15, unique=True, validators=[MinLengthValidator(3)])
    name = models.CharField(max_length=100)
    son_of = models.CharField(max_length=100)
    gender = models.CharField(max_length=6, choices=GENDER_CHOICES, default='Male')
    date_of_admission = models.DateField(default=date.today)
    court = models.CharField(max_length=20)
    offence = models.ForeignKey(Offence, on_delete=models.PROTECT, related_name='%(class)s_set')
    next_of_kin_name = models.CharField(max_length=100, null=True, blank=True)
    relationship = models.CharField(max_length=100, null=True, blank=True)
    telephone = models.CharField(max_length=13, null=True, blank=True)
    district = models.CharField(max_length=100, null=True, blank=True)
    subcounty = models.CharField(max_length=100, null=True, blank=True)
    village = models.CharField(max_length=100, null=True, blank=True)
    parish = models.CharField(max_length=100, null=True, blank=True)
    nin = models.CharField(max_length=14, null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    age_on_admission = models.IntegerField(null=True, blank=True)
    place_of_residence = models.CharField(max_length=255, null=True, blank=True)
    nationality = models.CharField(max_length=100, null=True, blank=True)
    tribe = models.CharField(max_length=100, null=True, blank=True)
    color_of_hair = models.CharField(max_length=100, null=True, blank=True)
    religion = models.CharField(max_length=100, null=True, blank=True)
    marital_status = models.CharField(max_length=100, null=True, blank=True)
    occupation = models.CharField(max_length=100, null=True, blank=True)
    level_of_education = models.CharField(max_length=100, null=True, blank=True)
    body_description_of_markings = models.CharField(max_length=255, null=True, blank=True)
    ward_allocated = models.ForeignKey(Ward, on_delete=models.PROTECT, related_name='%(class)s_set')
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

    def __str__(self):
        return f'Prisoner No. {self.prisoner_number} - {self.name} admitted successfully'


class Convict(_PrisonerBase):
    sentence = models.CharField(max_length=255)
    epd = models.DateField()
    lpd = models.DateField()

    @property
    def prisoner_status(self):
        if self.epd and self.epd <= date.today():
            return "Released"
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



# class Children(models.Model):
#     GENDER_CHOICES = [
#         ('Male', 'Male'),
#         ('Female', 'Female'),
#     ]
#     child_id = models.AutoField(primary_key=True)
#     child_name = models.CharField(max_length=100)
#     gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default='Male')
#     date_of_birth = models.DateField(default=date.today)
#
#     parent_convict = models.ForeignKey(Convict, on_delete=models.CASCADE, null=True,
#                                        blank=True, related_name='children')
#
#     parent_remand = models.ForeignKey(Remand, on_delete=models.CASCADE, null=True,
#                                       blank=True, related_name='children')
#
#     class Meta:
#         constraints = [
#             models.CheckConstraint(
#                 check=(
#                     (Q(parent_remand_isnull=True) | Q(parent_convict_isnull=False)) |
#                     (Q(parent_remand_isnull=False) | Q(parent_convict_isnull=True))
#                 ),
#                 name='exactly_one_parent'
#             )
#         ]
#
#     def clean(self):
#         if bool(self.parent_remand) == bool(self.parent_convict):
#             raise ValidationError("Child must have exactly one parent: either Convict or Remand")
#
#     @property
#     def parent_type(self):
#         return self.parent_remand or self.parent_convict
#
#     @property
#     def parent_name(self):
#         parent = self.parent_type
#         return parent.name if parent else "No Parent"
#
#     @property
#     def parent_number(self):
#         parent = self.parent_type
#         if self.parent_remand:
#             return parent.prisoner_number
#         if self.parent_convict:
#             return parent.prisoner_number
#         return ""
#
#     def __str__(self):
#         return f"{self.child_name} - child of {self.parent_name}"









