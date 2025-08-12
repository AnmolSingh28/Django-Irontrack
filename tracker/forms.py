from django import forms
from .models import UserProfile

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['user_name','age', 'gender', 'height', 'weight', 'nationality' ,'profile_picture']


from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import UserProfile

class CustomUserCreationForm(UserCreationForm):
    age = forms.IntegerField(required=True)
    gender = forms.ChoiceField(choices=[('M', 'Male'), ('F', 'Female')])
    height = forms.FloatField(label='Height (in cm)', required=True)
    weight = forms.FloatField(label='Weight (in kg)', required=True)
    nationality = forms.CharField(max_length=100)
    #profile_picture = forms.ImageField(upload_to='profile_pictures/', blank=True, null=True)

    class Meta:
        model = User
        fields = ['username', 'password1', 'password2', 'first_name', 'last_name', 'email',
                  'age', 'gender', 'height', 'weight', 'nationality' ]#'profile_picture']
