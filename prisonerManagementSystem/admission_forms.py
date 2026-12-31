from crispy_forms.templatetags.crispy_forms_field import css_class
from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit, Layout, Row, Column, HTML, Div
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Convict, Remand, Offence, Contact, Ward, Release, PrisonerPhoto, BodyMarking, \
    RemandDischarge, Visitation, Punishment  # FingerprintRecord

_REQUIRED_CONVICT = ('prisoner_number', 'name', 'son_of', 'sentence', 'court')
_REQUIRED_REMAND = ('prisoner_number', 'name', 'son_of', 'date_of_admission', 'offence', 'court')


class OffenceForm(forms.ModelForm):
    class Meta:
        model = Offence
        fields = ('offence',)
        labels = {
            'offence': 'Offence',
        }
        widgets = {
            'offence': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Register Offence'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Row(
                    Column('offence', css_class='col-md-6')
                ),
            ),
            Div(
                Submit('submit', 'Save Offence', css_class='btn btn-primary px-4'),

                HTML('<a href="{% url \'offences_list\' %}" class="btn btn-outline-secondary px-4">Cancel</a>'),
                css_class='d-flex gap-2 mt-4',
            )
        )


class WardForm(forms.ModelForm):
    class Meta:
        model = Ward
        fields = ('ward_name',)
        labels = {
            'ward_name': 'Ward'
        }
        widgets = {
            'ward_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Register Ward'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Row(
                    Column('ward_name', css_class='col-md-6')
                ),
            ),
            Div(
                Submit('submit', 'Save Ward', css_class='btn btn-primary px-4'),

                HTML('<a href="{% url \'wards_list\' %}" class="btn btn-outline-secondary px-4">Cancel</a>'),
                css_class='d-flex gap-2 mt-4',
            )

        )


class ContactForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = ('name', 'email', 'subject', 'message')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter full name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'example@gmail.com'}),
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter reason'}),
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Your message'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Row(
                    Column('name', css_class="col-md-12")
                ),
                Row(
                    Column('subject', css_class="col-md-12")
                ),
                Row(
                    Column('email', css_class="col-md-12")
                ),
                Row(
                    Column('message', css_class="col-md-12")
                ),
            ),
            # Div(
            #     Submit('submit', 'Send Message', css_class='btn btn-outline-primary w-50'),
            #     HTML('<a href="{% url \'home\' %}" class="btn btn-outline-secondary w-50">Cancel</a>'),
            #     css_class='d-flex gap-2 mt-4',
            # ),
        )


class ConvictForm(forms.ModelForm):
    class Meta:
        model = Convict
        exclude = ('prison',)
        widgets = {
            'prisoner_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'eg. UPS 001/26C'}),
            'date_of_admission': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'id_doa'}),
            'epd': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'lpd': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'id_dob'}),
            'age_on_admission': forms.NumberInput(
                attrs={'class': 'form-control', 'id': 'id_age', 'readonly': True, 'placeholder': 'Auto calculated'}),
            'gender': forms.RadioSelect(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name in self.fields:
            if field_name not in _REQUIRED_CONVICT:
                self.fields[field_name].required = False

        self.fields['age_on_admission'].disabled = True
        self.fields['age_on_admission'].required = False

        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            HTML(
                '''
                    <ul class="nav nav-tabs nav-fill bg-white shadow-sm rounded-top" id="convictTab" role="tablist">
                        <li class="nav-item" role="presentation">
                            <button class="nav-link active fw-bold" id="personal-tab" data-bs-toggle="tab" data-bs-target="#personal" type="button">
                                <i class="bi bi-person me-1"></i>Personal Details
                            </button>
                        </li>
                        <li class="nav-item" role="presentation">
                            <button class="nav-link fw-bold" id="case-tab" data-bs-toggle="tab" data-bs-target="#case" type="button">
                                <i class="bi bi-journal-text me-1"></i>Case/Sentence
                            </button>
                        </li>
                        <li class="nav-item" role="presentation">
                            <button class="nav-link fw-bold" id="next_of_kin-tab" data-bs-toggle="tab" data-bs-target="#next_of_kin" type="button">
                                <i class="bi bi-geo-alt me-1"></i>Next Of Kin Information
                            </button>
                        </li>
                        <li class="nav-item" role="presentation">
                            <button class="nav-link fw-bold" id="description-tab" data-bs-toggle="tab" data-bs-target="#description" type="button">
                                <i class="bi bi- me-1"></i>Residence/Description & Other Information
                            </button>
                        </li>
                    </ul>
                '''
            ),
            Div(
                Div(
                    Row(
                        Column('prisoner_number', css_class='col-md-4'),
                        Column('name', css_class='col-md-4'),
                        Column('nin', css_class='col-md-4'),
                        Column('date_of_birth', css_class='col-md-6'),
                    ),
                    Row(
                        Column('age_on_admission', css_class='col-md-4'),
                        Column('son_of', css_class='col-md-4'),
                        Column('gender', css_class='col-md-4'),
                    ),
                    css_class='tab-pane fade show active p-3',
                    css_id='personal'
                ),

                Div(
                    Row(
                        Column('date_of_admission', css_class='col-md-4'),
                        Column('court', css_class='col-md-4'),
                        Column('offence', css_class='col-md-4'),
                    ),
                    Row(
                        Column('sentence', css_class='col-md-4'),
                        Column('epd', css_class='col-md-4'),
                        Column('lpd', css_class='col-md-4'),
                    ),
                    css_class='tab-pane fade p-3',
                    css_id='case'
                ),

                Div(
                    Row(
                        Column('next_of_kin_name', css_class='col-md-4'),
                        Column('relationship', css_class='col-md-4'),
                        Column('telephone', css_class='col-md-4'),
                    ),
                    Row(
                        Column('district', css_class='col-md-4'),
                        Column('subcounty', css_class='col-md-4'),
                        Column('parish', css_class='col-md-4'),
                    ),
                    Row(
                        Column('village', css_class='col-md-6'),
                    ),
                    css_class='tab-pane fade p-3',
                    css_id='next_of_kin'
                ),

                Div(
                    Row(
                        Column('place_of_residence', css_class='col-md-4'),
                        Column('nationality', css_class='col-md-4'),
                        Column('tribe', css_class='col-md-4'),
                    ),
                    Row(
                        Column('color_of_hair', css_class='col-md-3'),
                        Column('religion', css_class='col-md-3'),
                        Column('marital_status', css_class='col-md-3'),
                        Column('occupation', css_class='col-md-3'),
                    ),
                    Row(
                        Column('level_of_education', css_class='col-md-6'),
                        Column('ward_allocated', css_class='col-md-6'),
                    ),
                    css_class='tab-pane fade p-3',
                    css_id='description'
                ),
                css_class='tab-content bg-white border border-top-0',
            ),

            Div(
                Submit('submit', 'Save Record', css_class='btn btn-primary w-50'),
                HTML('<a href="{% url \'convicts_list\' %}" class="btn btn-outline-secondary w-50">Cancel</a>'),
                css_class='d-flex gap-2 mt-4',
            )
        )

    def clean_prisoner_number(self):
        num = self.cleaned_data['prisoner_number']
        exists = (
                Convict.objects.filter(prisoner_number=num)
                .exclude(pk=self.instance.pk if self.instance.pk else None)
                .exists()
                or Remand.objects.filter(prisoner_number=num).exists()

        )

        if exists:
            raise ValidationError(
                'Prisoner number already assigned to a prisoner'
            )

        return num


class ConvictViewForm(ConvictForm):
    class Meta:
        model = Convict
        exclude = ('prison',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.disabled = True
            if isinstance(field.widget, forms.RadioSelect):
                field.widget.attrs.setdefault('class', 'form-check-input')
            else:
                field.widget.attrs['class'] = 'form-control'


class RemandForm(forms.ModelForm):
    class Meta:
        model = Remand
        exclude = ('prison',)
        widgets = {
            'prisoner_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'eg. UPS 001/26R'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'id_dob'}),
            'date_of_admission': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'id_doa'}),
            'next_court_date': forms.DateInput({'class': 'form-control', 'type': 'date'}),
            'age_on_admission': forms.NumberInput(
                attrs={'class': 'form-control', 'id': 'id_age', 'readonly': True, 'placeholder': 'Auto calculated'}),
            'gender': forms.RadioSelect(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name in self.fields:
            if field_name not in _REQUIRED_REMAND:
                self.fields[field_name].required = False

        self.fields['age_on_admission'].disabled = True
        self.fields['age_on_admission'].required = False

        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            HTML(
                '''
                    <ul class="nav nav-tabs nav-fill bg-white shadow-sm rounded-top" id="convictTab" role="tablist">
                        <li class="nav-item" role="presentation">
                            <button class="nav-link active fw-bold" id="personal-tab" data-bs-toggle="tab" data-bs-target="#personal" type="button">
                                <i class="bi bi-person me-1"></i>Personal Details
                            </button>
                        </li>
                        <li class="nav-item" role="presentation">
                            <button class="nav-link fw-bold" id="case-tab" data-bs-toggle="tab" data-bs-target="#case" type="button">
                                <i class="bi bi-journal-text me-1"></i>Case/Sentence
                            </button>
                        </li>
                        <li class="nav-item" role="presentation">
                            <button class="nav-link fw-bold" id="next_of_kin-tab" data-bs-toggle="tab" data-bs-target="#next_of_kin" type="button">
                                <i class="bi bi-geo-alt me-1"></i>Next Of Kin Information
                            </button>
                        </li>
                        <li class="nav-item" role="presentation">
                            <button class="nav-link fw-bold" id="description-tab" data-bs-toggle="tab" data-bs-target="#description" type="button">
                                <i class="bi bi- me-1"></i>Residence/Description & Other Information
                            </button>
                        </li>
                    </ul>
                '''
            ),
            Div(
                Div(
                    Row(
                        Column('prisoner_number', css_class='col-md-4'),
                        Column('name', css_class='col-md-4'),
                        Column('nin', css_class='col-md-4'),
                        Column('date_of_birth', css_class='col-md-6'),
                    ),
                    Row(
                        Column('age_on_admission', css_class='col-md-4'),
                        Column('son_of', css_class='col-md-4'),
                        Column('gender', css_class='col-md-4'),
                    ),
                    css_class='tab-pane fade show active p-3',
                    css_id='personal'
                ),

                Div(
                    Row(
                        Column('date_of_admission', css_class='col-md-6'),
                        Column('court', css_class='col-md-6'),
                    ),
                    Row(
                        Column('offence', css_class='col-md-6'),
                        Column('next_court_date', css_class='col-md-6')
                    ),
                    css_class='tab-pane fade p-3',
                    css_id='case'
                ),

                Div(
                    Row(
                        Column('next_of_kin_name', css_class='col-md-4'),
                        Column('relationship', css_class='col-md-4'),
                        Column('telephone', css_class='col-md-4'),
                    ),
                    Row(
                        Column('district', css_class='col-md-4'),
                        Column('subcounty', css_class='col-md-4'),
                        Column('parish', css_class='col-md-4'),
                    ),
                    Row(
                        Column('village', css_class='col-md-6'),
                    ),
                    css_class='tab-pane fade p-3',
                    css_id='next_of_kin'
                ),

                Div(
                    Row(
                        Column('place_of_residence', css_class='col-md-4'),
                        Column('nationality', css_class='col-md-4'),
                        Column('tribe', css_class='col-md-4'),
                    ),
                    Row(
                        Column('color_of_hair', css_class='col-md-3'),
                        Column('religion', css_class='col-md-3'),
                        Column('marital_status', css_class='col-md-3'),
                        Column('occupation', css_class='col-md-3'),
                    ),
                    Row(
                        Column('level_of_education', css_class='col-md-6'),
                        Column('ward_allocated', css_class='col-md-6'),
                    ),
                    css_class='tab-pane fade p-3',
                    css_id='description'
                ),
                css_class='tab-content bg-white border border-top-0',
            ),

            Div(
                Submit('submit', 'Save Record', css_class='btn btn-primary w-50'),
                HTML('<a href="{% url \'remands_list\' %}" class="btn btn-outline-secondary w-50">Cancel</a>'),
                css_class='d-flex gap-2 mt-4',
            )
        )

    def clean_prisoner_number(self):
        num = self.cleaned_data['prisoner_number']
        exists = (
                Remand.objects.filter(prisoner_number=num)
                .exclude(pk=self.instance.pk if self.instance.pk else None)
                .exists()
                or Convict.objects.filter(prisoner_number=num).exists()

        )

        if exists:
            raise ValidationError(
                'Prisoner number already used by a Remand or Convict'
            )

        return num


class RemandViewForm(RemandForm):
    class Meta:
        model = Remand
        exclude = ('prison',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.disabled = True
            if isinstance(field.widget, forms.RadioSelect):
                field.widget.attrs.setdefault('class', 'form-check-input')
            else:
                field.widget.attrs['class'] = 'form-control'


class ReleaseForm(forms.ModelForm):
    class Meta:
        model = Release
        fields = (
            "release_date",
            "release_type",
            "witness_name",
            "witness_contact",
            "next_of_kin_notified",
            "properties_returned",
            "remarks",
        )
        widgets = {
            "release_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "release_type": forms.Select(attrs={"class": "form-control"}),
            "witness_name": forms.TextInput(attrs={"class": "form-control"}),
            "witness_contact": forms.TextInput(attrs={"class": "form-control"}),
            "next_of_kin_notified": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "properties_returned": forms.Textarea(
                attrs={"class": "form-control", "rows": 2}
            ),
            "remarks": forms.Textarea(
                attrs={"class": "form-control", "rows": 2}
            ),
        }
        labels = {
            "release_date": "Release Date",
            "release_type": "Release Type",
            "witness_name": "Witness Name",
            "witness_contact": "Witness Contact",
            "next_of_kin_notified": "Next Of Kin Notified",
            "properties_returned": "Properties Returned",
            "remarks": "Remarks",
        }

    def __init__(self, *args, convict=None, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.convict = convict
        self.user = user

    def clean(self):
        cleaned = super().clean()
        if self.convict is None:
            raise forms.ValidationError("A convict is required for release.")
        if self.user is None or not getattr(self.user, "is_authenticated", False):
            raise forms.ValidationError("An authenticated user is required.")
        return cleaned

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.convict = self.convict
        obj.released_by = self.user
        if commit:
            obj.save()
        return obj


class RemandDischargeForm(forms.ModelForm):
    class Meta:
        model = RemandDischarge
        fields = (
            "discharge_date",
            "discharge_type",
            "court",
            "witness_name",
            "witness_contact",
            "next_of_kin_notified",
            "properties_returned",
            "remarks",
        )
        widgets = {
            "discharge_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "discharge_type": forms.Select(attrs={"class": "form-control"}),
            "court": forms.TextInput(attrs={"class": "form-control"}),
            "witness_name": forms.TextInput(attrs={"class": "form-control"}),
            "witness_contact": forms.TextInput(attrs={"class": "form-control"}),
            "next_of_kin_notified": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "properties_returned": forms.Textarea(
                attrs={"class": "form-control", "rows": 2}
            ),
            "remarks": forms.Textarea(
                attrs={"class": "form-control", "rows": 2}
            ),
        }
        labels = {
            "discharge_date": "Discharge Date",
            "discharge_type": "Discharge Type",
            "court": "Court",
            "witness_name": "Witness Name",
            "witness_contact": "Witness Contact",
            "next_of_kin_notified": "Next Of Kin Notified",
            "properties_returned": "Properties Returned",
            "remarks": "Remarks",
        }

    def __init__(self, *args, remand=None, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.remand = remand
        self.user = user

    def clean(self):
        cleaned = super().clean()
        if self.remand is None:
            raise forms.ValidationError("A remand is required for discharge.")
        if self.user is None or not getattr(self.user, "is_authenticated", False):
            raise forms.ValidationError("An authenticated user is required.")
        return cleaned

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.remand = self.remand
        obj.discharged_by = self.user
        if commit:
            obj.save()
        return obj


class PrisonerPhotoForm(forms.ModelForm):
    class Meta:
        model = PrisonerPhoto
        fields = ("image", "photo_type", "caption", "is_primary")
        widgets = {
            "image": forms.ClearableFileInput(
                attrs={"class": "form-control", "accept": "image/*"}
            ),
            "photo_type": forms.Select(attrs={"class": "form-control"}),
            "caption": forms.TextInput(attrs={"class": "form-control"}),
            "is_primary": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }
        labels = {
            "image": "Image",
            "photo_type": "Photo Type",
            "caption": "Caption",
            "is_primary": "Is Primary",
        }

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image is None:
            raise forms.ValidationError("Please select an image file.")
        if image.size > 5 * 1024 * 1024:
            raise forms.ValidationError(
                "Image is too large. Maximum allowed size is 5 MB."
            )
        return image


class BodyMarkingForm(forms.ModelForm):
    class Meta:
        model = BodyMarking
        fields = (
            "body_part", "marking_type", "description", "size_cm", "photo",
        )
        widgets = {
            "body_part": forms.Select(attrs={"class": "form-control"}),
            "marking_type": forms.Select(attrs={"class": "form-control"}),
            "description": forms.TextInput(attrs={"class": "form-control"}),
            "size_cm": forms.TextInput(attrs={"class": "form-control"}),
            "photo": forms.ClearableFileInput(
                attrs={"class": "form-control", "accept": "image/*"}
            ),
        }
        labels = {
            "body_part": "Body Part",
            "marking_type": "Marking Type",
            "description": "Description",
            "size_cm": "Size (Cm)",
            "photo": "Photo",
        }

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo and photo.size > 5 * 1024 * 1024:
            raise forms.ValidationError(
                "Photo is too large. Maximum allowed size is 5 MB."
            )
        return photo


# class FingerprintRecordForm(forms.ModelForm):
#     class Meta:
#         model = FingerprintRecord
#         fields = ('finger', 'template_hash', 'afis_id')
#         widgets = {
#             'template_hash': forms.TextInput(attrs={'class': 'form-control'}),
#             'afis_id': forms.TextInput(attrs={'class': 'form-control'}),
#         }

class PunishmentForm(forms.ModelForm):
    class Meta:
        model = Punishment
        fields = [
            "punishment_type", "severity", "duration_days",
            "details", "given_by",
        ]
        labels = {
            "punishment_type": "Type of Punishment",
            "severity": "Indiscipline Level",
            "duration_days": "Duration",
            "details": "Details",
            "given_by": "Punishment Given By",
        }
        widgets = {
            "punishment_type": forms.Select(attrs={"class": "form-control",}),
            "severity": forms.Select(attrs={"class": "form-control",}),

            "duration_days": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "eg. 7 Days",
            }),
            "details": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Details offence & punishment",
            }),

            "given_by": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter Rank and Name of officer",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = "post"
        self.helper.form_tag = False  # <form> is already in the template
        self.helper.layout = Layout(
            Row(
                Column("punishment_type", css_class="col-md-6"),
                Column("severity", css_class="col-md-6"),
            ),
            Row(
                Column("given_by", css_class="col-md-6"),
                Column("duration_days", css_class="col-md-6"),
            ),
            "details",
            HTML(
                '<div class="text-center mt-4">'
                '<div class="d-inline-flex gap-3">'
                '<button type="submit" class="btn btn-primary px-4 py-2">Save</button>'
                '<button type="button" class="btn btn-outline-secondary px-4 py-2" '
                'onclick="history.back()">Cancel</button>'
                '</div></div>'
            ),
        )


class VisitationForm(forms.ModelForm):
    class Meta:
        model = Visitation
        fields = [
            "visitor_name", "relationship", "visit_date",
            "visitor_nin", "visitor_phone", "purpose",
            "in_time", "out_time", "visitor_address",
        ]
        labels = {
            "visitor_name": "Visitor's Full Name",
            "relationship": "Relationship to Prisoner",
            "visitor_nin": "Visitor's NIN",
            "visitor_phone": "Visitor's Phone Number",
            "visitor_address": "Visitor's Address",
            "purpose": "Purpose of Visit",
            "visit_date": "Visit Date",
            "in_time": "Time In",
            "out_time": "Time Out",
        }
        widgets = {
            "visitor_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter name of the visitor",
            }),

            "relationship": forms.Select(attrs={"class": "form-select"}),

            "visitor_nin": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "eg. CMxxxxxxxxxxxx"
            }),
            "visitor_phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Format is +256 or 07"
            }),

            "visitor_address": forms.Textarea(attrs={
                "class": "form-control", "rows": 2,
                "placeholder": "District-Subcounty-Parish-Village",
            }),

            "purpose": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter reason for visitation"
            }),

            "visit_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),

            "in_time": forms.TimeInput(attrs={
                "class": "form-control",
                "placeholder": "HH:MM (e.g. 09:30)",
            }),
            "out_time": forms.TimeInput(attrs={
                "class": "form-control",
                "placeholder": "HH:MM (e.g. 14:45)",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for optional in ("visitor_nin", "visitor_phone", "visitor_address",
                         "purpose", "in_time", "out_time"):
            self.fields[optional].required = False

        self.helper = FormHelper()
        self.helper.form_method = "post"
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Row(
                Column("visitor_name", css_class="col-md-6"),
                Column("relationship", css_class="col-md-6"),
            ),
            Row(
                Column("visit_date", css_class="col-md-6"),
                Column("visitor_nin", css_class="col-md-6"),
            ),
            Row(
                Column("visitor_phone", css_class="col-md-6"),
                Column("purpose", css_class="col-md-6"),
            ),
            Row(
                Column("in_time", css_class="col-md-6"),
                Column("out_time", css_class="col-md-6"),
            ),
            "visitor_address",
            HTML(
                '<div class="text-center mt-4">'
                '<div class="d-inline-flex gap-3">'
                '<button type="submit" class="btn btn-primary px-4 py-2">Save</button>'
                '<button type="button" class="btn btn-outline-secondary px-4 py-2" '
                'onclick="history.back()">Cancel</button>'
                '</div></div>'
            ),
        )
