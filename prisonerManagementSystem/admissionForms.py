from django import forms
from django.views import defaults

from .models import Convict,Remand, Offence, Ward
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit, Layout, Row, Column, HTML, Div, Field


class OffenceForm(forms.ModelForm):
    class Meta:
        model = Offence
        fields = '__all__'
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

                    HTML('<a href="{% url "offences_list" %}" class="btn btn-outline-secondary px-4">Cancel</a>'),
                    css_class='d-flex gap-2 mt-4',
                )

            )

class WardForm(forms.ModelForm):
    class Meta:
        model = Ward
        fields = '__all__'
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

                    HTML('<a href="{% url "wards_list" %}" class="btn btn-outline-secondary px-4">Cancel</a>'),
                    css_class='d-flex gap-2 mt-4',
                )

            )


class ConvictForm(forms.ModelForm):

    class Meta:
        model = Convict
        fields = '__all__'
        widgets = {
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
            if field_name not in ['prisoner_number', 'name', 'son_of', 'sentence', 'court']:
                self.fields[field_name].required = False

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
                HTML('<a href="{% url "convicts_list" %}" class="btn btn-outline-secondary w-50">Cancel</a>'),
                css_class='d-flex gap-2 mt-4',
            )
        )

class ConvictViewForm(ConvictForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.disabled = True
            field.widget.attrs['class'] = 'form-control'


class RemandForm(forms.ModelForm):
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
            if field_name not in ['prisoner_number', 'name', 'son_of', 'date_of_admission', 'court']:
                self.fields[field_name].required = False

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
                HTML('<a href="{% url "remands_list" %}" class="btn btn-outline-secondary w-50">Cancel</a>'),
                css_class='d-flex gap-2 mt-4',
            )
        )

class RemandViewForm(RemandForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.disabled = True
            field.widget.attrs['class'] = 'form-control'


















