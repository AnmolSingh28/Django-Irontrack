# models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid

class Workout(models.Model):
    user=models.ForeignKey(User, on_delete=models.CASCADE)
    workout = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    name=models.CharField(max_length=100, blank=True, null=True)
    duration = models.PositiveIntegerField(default=0)
    
 

    def __str__(self):
        return self.name

class Exercise(models.Model):
    workout = models.ForeignKey(Workout, on_delete=models.CASCADE, related_name='exercises')
    exercise_name = models.CharField(max_length=100)
    reps = models.PositiveIntegerField()
    weight = models.DecimalField(max_digits=5, decimal_places=2)
    duration = models.PositiveIntegerField()
    name=models.CharField(max_length=100, blank=True, null=True)


class UserProfile(models.Model):
    GENDER_CHOICES = (
        ('M' , 'Male'),
        ('F','Female'),
        ('O','Other'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    age = models.PositiveIntegerField(null=True, blank=True)
    height = models.DecimalField(max_digits=5, decimal_places=2,null=True, blank=True)  
    weight = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    gender= models.CharField(max_length=1, choices=GENDER_CHOICES,null=True)
    nationality = models.CharField(max_length=50, null=True, blank=True)
    user_name = models.CharField(max_length=100,null=True, blank=True)
    profile_picture = models.ImageField(upload_to='profile_pictures/', blank=True, null=True)

    def __str__(self):
        return self.user.username
    
class ExerciseLibrary(models.Model):
    name=models.CharField(max_length=100)
    body_part=models.CharField(max_length=100)
    target=models.TextField(blank=True, null=True)
    equipment=models.CharField(max_length=100, blank=True, null=True)
    difficulty=models.CharField(max_length=50, blank=True, null=True)
    img_url=models.URLField(blank=True, null=True,max_length=500)
    instructions=models.TextField(default=list, blank=True, null=True)
    def __str__(self):
        return f"{self.name} ({self.body_part}) ({self.img_url})"   

class TwoFactorAuthentication(models.Model):
    user=models.ForeignKey(User, on_delete=models.CASCADE)
    code=models.CharField(max_length=6)
    method = models.CharField(max_length=10, choices=(('email', 'Email'), ('sms', 'SMS')))
    created_at = models.DateTimeField(auto_now_add=True)
    is_used=models.BooleanField(default=False)
    def is_expired(self):
        return timezone.now() > self.created_at + timezone.timedelta(minutes=10)