from django import forms
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.models import Group, User

from .models import About, AboutStatistics, Offence, Prison, Ward
from .permissions import ROLE_GROUPS


class BootstrapModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css_class = "form-check-input" if isinstance(field.widget, forms.CheckboxInput) else "form-control"
            field.widget.attrs["class"] = css_class


class StationForm(BootstrapModelForm):
    class Meta:
        model = Prison
        fields = ("prison_name", "address", "telephone", "email")


class PortalStaffForm(forms.ModelForm):
    role = forms.ChoiceField(choices=())
    password = forms.CharField(
        label="Temporary password",
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Set a password for a new account. Leave blank when editing to keep the current password.",
    )

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "is_active")

    def __init__(self, *args, allow_admin_role=False, **kwargs):
        super().__init__(*args, **kwargs)
        roles = ROLE_GROUPS if allow_admin_role else ROLE_GROUPS[1:]
        self.fields["role"].choices = [(role, role) for role in roles]
        self.fields["role"].initial = "Viewer"
        if self.instance.pk:
            current = self.instance.groups.filter(name__in=ROLE_GROUPS).values_list("name", flat=True).first()
            self.initial["role"] = current or "Viewer"
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-check-input" if isinstance(field.widget, forms.CheckboxInput) else "form-control"

    def clean_password(self):
        password = self.cleaned_data.get("password")
        if not self.instance.pk and not password:
            raise forms.ValidationError("A temporary password is required for a new account.")
        if password:
            validate_password(password, self.instance)
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        user.is_staff = True
        if commit:
            user.save()
            user.groups.set([Group.objects.get(name=self.cleaned_data["role"])])
        return user


class OffencePortalForm(BootstrapModelForm):
    class Meta:
        model = Offence
        fields = ("offence",)
        widgets = {
            "ward_name": forms.TextInput(attrs={
                "class": "form-control form-control",
            }),
        }


class WardPortalForm(BootstrapModelForm):
    class Meta:
        model = Ward
        fields = ("ward_name",)
        widgets = {
            "ward_name": forms.TextInput(attrs={
                "class": "form-control form-control",
            }),
        }


class AboutPortalForm(BootstrapModelForm):
    class Meta:
        model = About
        fields = (
            "title", "about_text", "challenges_title", "challenges_text",
            "modern_era_title", "modern_era_text", "vision", "mission", "goal",
        )
        widgets = {
            "about_text": forms.Textarea(attrs={"rows": 5}),
            "challenges_text": forms.Textarea(attrs={"rows": 4}),
            "modern_era_text": forms.Textarea(attrs={"rows": 4}),
            "vision": forms.Textarea(attrs={"rows": 3}),
            "mission": forms.Textarea(attrs={"rows": 3}),
            "goal": forms.Textarea(attrs={"rows": 3}),
        }


class AboutStatisticsPortalForm(BootstrapModelForm):
    class Meta:
        model = AboutStatistics
        exclude = ("about", "updated_at")
