from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit, Layout, Row, Column, HTML, Div
from django.core.exceptions import ValidationError

from .models import Convict,Remand, Offence, Ward

_REQUIRED_CONVICT = ('prisoner_number', 'name', 'son_of', 'sentence', 'court')
_REQUIRED_REMAND = ('prisoner_number', 'name', 'son_of', 'date_of_admission', 'court')


class CreatableModelChoiceField(forms.ModelChoiceField):
    widget = forms.TextInput

    def __init__(self, queryset, label_field, **kwargs):
        self.label_field = label_field
        kwargs.setdefault('widget', forms.TextInput(attrs={'list': 'autocomplete-list'}))
        super().__init__(queryset, **kwargs)

    def prepare_value(self, value):
        if hasattr(value, self.label_field):
            return getattr(value, self.label_field)
        return value

    def clean(self, value):
        if value in self.empty_values and self.required:
            raise forms.ValidationError(self.error_messages['required'], code='required')


class OffenceForm(forms.ModelForm):
    class Meta:
        model = Offence
        fields = ('offence',)
        labels = {
            'offence': 'Offence',
        }
        widgets = {
            'offence': forms.TextInput(attrs={'class': 'form-control'}),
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
            'ward_name': forms.TextInput(attrs={'class': 'form-control'}),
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


class ConvictForm(forms.ModelForm):
    offence = CreatableModelChoiceField(
        queryset=Offence.objects.all(),
        label_field='Offence',
        required=False,
    )
    ward = CreatableModelChoiceField(
        queryset=Ward.objects.all(),
        label_field='ward_name',
        required=False,
    )

    class Meta:
        model = Convict
        fields = '__all__'
        widgets = {
            'prisoner_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'eg. UPS 001/26c'}),
            'date_of_admission': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'id_doa'}),
            'epd': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'lpd': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'id_dob'}),
            'age_on_admission': forms.NumberInput(attrs={'class': 'form-control', 'id': 'id_age', 'readonly': True, 'placeholder': 'Auto calculated'}),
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
                        Column('level_of_education', css_class='col-md-4'),
                        Column('body_description_of_markings', css_class='col-md-4'),
                        Column('ward_allocated', css_class='col-md-4'),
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

    def clean_offence(self):
        cleaned_offence = self.cleaned_data.get['offence']
        if isinstance(cleaned_offence, str):
            cleaned_offence = cleaned_offence.title()
        return cleaned_offence

    def clean_ward(self):
        cleaned_ward = self.cleaned_data.get['offence']
        if isinstance(cleaned_ward, str):
            cleaned_ward = cleaned_ward.title()
        return cleaned_ward

    def save(self, commit=True):
        instance = super().save(commit=True)

        offence = self.cleaned_data.get('offence')
        if isinstance(offence, str):
            offence, _ = Offence.objects.get_or_create(
                offence__iexact=offence,
                defaults={'offence': offence}
            )
        instance.offence = offence

        ward = self.cleaned_data.get('ward')
        if isinstance(ward, str):
            ward, _ = Ward.objects.get_or_create(
                ward__iexact=ward,
                defaults={'ward': ward}
            )
        instance.ward = ward

        if commit:
            instance.save()
            self.save_m2m()
        return instance


class ConvictViewForm(ConvictForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.disabled = True
            if isinstance(field.widget, forms.RadioSelect):
                field.widget.attrs.setdefault('class', 'form-check-input')
            else:
                field.widget.attrs['class'] = 'form-control'


class RemandForm(forms.ModelForm):
    offence = CreatableModelChoiceField(
        queryset=Offence.objects.all(),
        label_field='Offence',
        required=False,
    )
    ward = CreatableModelChoiceField(
        queryset=Ward.objects.all(),
        label_field='ward_name',
        required=False,
    )

    class Meta:
        model = Remand
        fields = '__all__'
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'id_dob'}),
            'date_of_admission': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'id_doa'}),
            'next_court_date': forms.DateInput({'class': 'form-control', 'type': 'date'}),
            'age_on_admission': forms.NumberInput(attrs={'class': 'form-control', 'id': 'id_age', 'readonly': True, 'placeholder': 'Auto calculated'}),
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
                        Column('level_of_education', css_class='col-md-4'),
                        Column('body_description_of_markings', css_class='col-md-4'),
                        Column('ward_allocated', css_class='col-md-4'),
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

    def clean_offence(self):
        cleaned_offence = self.cleaned_data.get['offence']
        if isinstance(cleaned_offence, str):
            cleaned_offence = cleaned_offence.title()
        return cleaned_offence

    def clean_ward(self):
        cleaned_ward = self.cleaned_data.get['offence']
        if isinstance(cleaned_ward, str):
            cleaned_ward = cleaned_ward.title()
        return cleaned_ward

    def save(self, commit=True):
        instance = super().save(commit=True)

        offence = self.cleaned_data.get('offence')
        if isinstance(offence, str):
            offence, _ = Offence.objects.get_or_create(
                offence__iexact=offence,
                defaults={'offence': offence}
            )
        instance.offence = offence

        ward = self.cleaned_data.get('ward')
        if isinstance(ward, str):
            ward, _ = Ward.objects.get_or_create(
                ward__iexact=ward,
                defaults={'ward': ward}
            )
        instance.ward = ward

        if commit:
            instance.save()
            self.save_m2m()
        return instance


class RemandViewForm(RemandForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.disabled = True
            if isinstance(field.widget, forms.RadioSelect):
                field.widget.attrs.setdefault('class', 'form-check-input')
            else:
                field.widget.attrs['class'] = 'form-control'

