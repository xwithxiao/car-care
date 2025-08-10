# # 

# class UserRegisterForm(UserCreationForm):
#     role = forms.ChoiceField(choices=User.ROLE_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}))

#     class Meta:
#         model = User
#         fields = ['username', 'email', 'role', 'password1', 'password2']
from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Vehicle, ServiceRequest
from .models import Vehicle
from .models import User
from .models import Garage

class UserRegisterForm(UserCreationForm):
    role = forms.ChoiceField(choices=User.ROLE_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}))

    class Meta:
        model = User
        fields = ['username', 'email', 'role', 'password1', 'password2']
        

class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'profile_picture', 'location_name','latitude','longitude']
        widgets = {
            'location': forms.TextInput(attrs={'class': 'form-control', 'readonly': True}),  # initially readonly
        }
      

class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ['brand', 'model', 'license_plate', 'year']

class ServiceRequestForm(forms.ModelForm):
    class Meta:
        model = ServiceRequest
        fields = ['vehicle', 'description']

class MechanicRegisterForm(UserRegisterForm):
    garage = forms.ModelChoiceField(queryset=Garage.objects.all(), required=True, label="Select Garage")

    class Meta(UserRegisterForm.Meta):
        fields = UserRegisterForm.Meta.fields + ['garage']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'mechanic'
        user.garage = self.cleaned_data['garage']
        if commit:
            user.save()
        return user
