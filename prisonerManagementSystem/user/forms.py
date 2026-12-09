from idlelib import autocomplete

from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django import forms

class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'email')

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)

            for field in self.fields:
                self.fields[field].widget.attrs.update({'class': 'form-control'})

                self.fields['password1'].help_text = None
                self.fields['password1'].label = 'Password'

                self.fields['password2'].help_text = None
                self.fields['password2'].label = 'Retype Password'


class UserLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super(UserLoginForm, self).__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Username', 'autocomplete': 'off'})
        self.fields['password'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Password', 'autocomplete': 'new-password'})

