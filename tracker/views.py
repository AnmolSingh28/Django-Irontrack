# views.py
from django.shortcuts import render, redirect
from tracker.models import Workout, Exercise,UserProfile
from django.utils.timezone import now
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.shortcuts import render, redirect,get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login
from datetime import timedelta
from .forms import  CustomUserCreationForm
from django.db.models import Sum
from datetime import datetime, timedelta
from django.db.models import Count
from django.views.decorators.csrf import csrf_exempt

@login_required
def add_workout(request):
    if request.method == 'POST':
        try:
            workout_name = request.POST['name']
            total_duration = int(request.POST.get('total_duration', 0))

            workout = Workout.objects.create(
                name=workout_name,
                user=request.user,
                duration=round(total_duration / 60)
            )

            exercise_names = request.POST.getlist('exercise_name')
            reps_list = request.POST.getlist('reps')
            weight_list = request.POST.getlist('weight')

            for i in range(len(exercise_names)):
                Exercise.objects.create(
                    workout=workout,
                    name=exercise_names[i],
                    reps=reps_list[i],
                    weight=weight_list[i],
                    duration=0
                )

            request.session['selected_exercises'] = []
            return redirect('logbook')

        except Exception as e:
            return render(request, 'tracker/add_workout.html', {
                'error': f"An error occurred: {str(e)}"
            })

    # 🟢 Force clear so it opens blank
    request.session['selected_exercises'] = []
    return render(request, 'tracker/add_workout.html', {
        'selected_exercises': []
    })


def user_login(request):
    if request.method=="POST":
        username=request.POST['username']
        password=request.POST['password']
        print(f"Login attempt - Username: {username}")
        
        user=authenticate(request,username=username,password=password)
        
        if user is not None:
            if user.is_active:
                login(request,user)
                print(f"User {username} logged in successfully.")   
                return redirect("dash_board")
        else:
            print(f"Failed login attempt for user {username}.")
            return render(request,'tracker/login.html',{'error':'Account not active. Please verify your email.'})
    else:
        return render(request,'tracker/login.html',{'error':'Invalid username or password.'})
    return render(request,'tracker/login.html')

from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.core.cache import cache
from django.conf import settings
import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException
from .forms import CustomUserCreationForm
from .models import UserProfile
from .utils import generate_otp

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST, request.FILES)
        
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data['email'].lower()
            user.is_active = False
            user.save()
            UserProfile.objects.create(
                user=user,
                age=form.cleaned_data['age'],
                gender=form.cleaned_data['gender'],
                height=form.cleaned_data['height'],
                weight=form.cleaned_data['weight'],
                nationality=form.cleaned_data['nationality']
            )
            otp = generate_otp()
            cache.set(f'register_otp_{user.email}', otp, timeout=300)
            request.session['register_email'] = user.email

            # Debug print
            print(f"Generated OTP: {otp}")  # Check if OTP is generated
            print(f"Session email: {request.session.get('register_email')}")  # Check session

            # Send OTP email
            try:
                configuration = sib_api_v3_sdk.Configuration()
                configuration.api_key['api-key'] = settings.BREVO_API_KEY
                api_instance = sib_api_v3_sdk.TransactionalEmailsApi(
                    sib_api_v3_sdk.ApiClient(configuration)
                )
                email_data = sib_api_v3_sdk.SendSmtpEmail(
                    to=[{"email": user.email}],
                    sender={"email": settings.EMAIL_HOST_USER},
                    subject="Verify Your Email",
                    html_content=f"Your OTP is: {otp}"
                )
                api_instance.send_transac_email(email_data)
                
                # IMPORTANT: Return redirect after successful email send
                return redirect('verify_registration_otp')
                
            except Exception as e:
                print(f"Email error: {e}")
                return render(request, 'tracker/register.html', {
                    'form': form,
                    'error': 'Failed to send OTP. Please try again.'
                })

        else:
            return render(request, 'tracker/register.html', {'form': form})
    
    form = CustomUserCreationForm()
    return render(request, 'tracker/register.html', {'form': form})
from django.contrib.auth import logout
def logout_view(request):
    logout(request)
    request.session.flush()  
    return render(request, 'tracker/logout.html')

from rest_framework_simplejwt.tokens import AccessToken
from .models import User
from django.shortcuts import render, redirect

def verify_registration_otp(request):
    # Check if email exists in session
    email = request.session.get('register_email')
    if not email:
        print("No email in session - redirecting to register")
        return redirect('register')

    if request.method == 'POST':
        otp_entered = request.POST.get('otp')
        otp_actual = cache.get(f'register_otp_{email}')
        
        print(f"Entered OTP: {otp_entered}, Actual OTP: {otp_actual}")  # Debug

        if otp_entered and otp_entered == otp_actual:
            try:
                user = User.objects.get(email=email)
                user.is_active = True
                user.save()
                
                # Clean up
                if 'register_email' in request.session:
                    del request.session['register_email']
                cache.delete(f'register_otp_{email}')
                
                login(request, user)
                print("OTP verified successfully")
                return redirect('verification_success')
                
            except User.DoesNotExist:
                print("User not found")
                return redirect('register')
        
        # Wrong OTP
        print("Invalid OTP")
        return render(request, 'tracker/otp_verify_register.html', {
            'email': email,
            'error': 'Invalid OTP. Please try again.'
        })
    
    # GET request - show OTP form
    print("Showing OTP form")  # Debug
    return render(request, 'tracker/otp_verify_register.html', {'email': email})
def verification_success(request):
    return render(request, 'tracker/verification_success.html')
from django.core.mail import send_mail
from django.contrib.auth.models import User
from django.urls import reverse
from .utils import generate_password_reset_token
from django.shortcuts import render  
def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').lower().strip()
        if not User.objects.filter(email=email).exists():
            return render(request, 'tracker/user_not_found.html')
        
        otp = generate_otp()
        cache.set(f'forgot_otp_{email}', otp, timeout=300)
        request.session['reset_email'] = email
        
        # Send OTP email
        try:
            configuration = sib_api_v3_sdk.Configuration()
            configuration.api_key['api-key'] = settings.BREVO_API_KEY
            api_instance = sib_api_v3_sdk.TransactionalEmailsApi(sib_api_v3_sdk.ApiClient(configuration))
            email_data = sib_api_v3_sdk.SendSmtpEmail(
                to=[{"email": email}],
                sender={"email": settings.EMAIL_HOST_USER},
                subject="Password Reset OTP",
                html_content=f"Your OTP is: <strong>{otp}</strong>"
            )
            api_instance.send_transac_email(email_data)
        except Exception:
            return render(request, 'tracker/forgot_password.html', {
                'error': 'Failed to send OTP. Please try again.'
            })
        
        return redirect('verify_password_otp')
    
    return render(request, 'tracker/forgot_password.html')
def verify_password_otp(request):
    email = request.session.get('reset_email')
    if not email:
        return redirect('forgot_password')

    if request.method == 'POST':
        otp_entered = request.POST.get('otp', '')
        otp_actual = cache.get(f'forgot_otp_{email}')
        
        if otp_entered and otp_actual and otp_entered == otp_actual:
            # Store verification in session
            request.session['otp_verified'] = True
            return redirect('reset_password')
        
        return render(request, 'tracker/verify_otp.html', {
            'email': email,
            'error': 'Invalid OTP. Please try again.'
        })
    
    return render(request, 'tracker/verify_otp.html', {'email': email})
def reset_password(request):
    email = request.session.get('reset_email')
    if not email or not request.session.get('otp_verified'):
        return redirect('forgot_password')

    if request.method == 'POST':
        new_password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        
        if new_password != confirm_password:
            return render(request, 'tracker/reset_password.html', {
                'email': email,
                'error': 'Passwords do not match.'
            })
        
        # Update all users with this email (handles duplicate emails)
        users = User.objects.filter(email=email)
        if users.exists():
            for user in users:
                user.set_password(new_password)
                user.save()
            
            # Clear session and cache
            request.session.flush()
            cache.delete(f'forgot_otp_{email}')
            
            return redirect('new_password_saved')
    
    return render(request, 'tracker/reset_password.html', {'email': email})
def new_password_saved(request):
    return render(request,'tracker/new_password_saved.html')
                    
from collections import defaultdict
import json
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Exercise

@login_required
def user_dashboard(request):
    user = request.user
    exercises = Exercise.objects.filter(workout__user=user).order_by('workout__created_at')
    workouts = Workout.objects.filter(user=user).order_by('created_at')
    weight_data = defaultdict(float)
    reps_data = defaultdict(int)
    duration_data = defaultdict(float)
    workout_days = set()
    for workout in workouts:
        day = workout.created_at.strftime('%Y-%m-%d')
        duration_in_minutes = float(workout.duration or 0) / 60
        duration_data[day] += duration_in_minutes
        workout_days.add(day)
    for exercise in exercises:
        day = exercise.workout.created_at.strftime('%Y-%m-%d')
        weight_data[day] += float(exercise.weight or 0)
        reps_data[day] += int(exercise.reps or 0)
    context = {
        'weight_data': json.dumps(weight_data),
        'reps_data': json.dumps(reps_data),
        'duration_data': json.dumps(duration_data),
        'workout_days': json.dumps(list(workout_days)),
    }
    return render(request, 'tracker/user_dashboard.html', context)
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import UserProfile
from .forms import UserProfileForm

@login_required
def profile_view(request):
    user = request.user

    # Create UserProfile if it doesn't exist
    profile, created = UserProfile.objects.get_or_create(
        user=user,
        defaults={'user_name': user.username}
    )

    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect('profile')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = UserProfileForm(instance=profile)

    context = {
        'form': form,
        'is_verified': profile.is_verified,
        'username': user.username,
        'email': user.email,
        'profile_pic': profile.profile_picture.url if profile.profile_picture else None
    }
    return render(request, 'profile.html', context)
                   
@login_required
def workout_detail(request, workout_id):
    workout = get_object_or_404(Workout, id=workout_id)
    print(workout.exercises.all())
    return render(request, 'tracker/workout_detail.html', {'workout': workout})

@login_required
def dash_board(request):
    user = request.user

    workouts = Workout.objects.filter(user=user)
    exercises = Exercise.objects.filter(workout__user=user)

    weight_data = defaultdict(float)
    duration_data = defaultdict(float)
    workout_days = set()
    total_weight = 0
    total_duration = 0

    for workout in workouts:
        date = workout.created_at.strftime('%Y-%m-%d')
        workout_days.add(date)
        duration_minutes = float(workout.duration or 0) / 60
        duration_data[date] += duration_minutes

        if workout.created_at.month == now().month:
            total_duration += duration_minutes

    for ex in exercises:
        date = ex.workout.created_at.strftime('%Y-%m-%d')
        weight_data[date] += float(ex.weight or 0)

        if ex.workout.created_at.month == now().month:
            total_weight += float(ex.weight or 0)

    context = {
        'total_weight': total_weight,
        'total_duration': int(total_duration),
        'weight_percent': min(int(total_weight / 1000 * 100), 100),
        'duration_percent': min(int(total_duration / 300 * 100), 100),
        'workout_days': json.dumps(list(workout_days)),
    }

    return render(request, 'tracker/dashboard.html', context)

@login_required
def home(request):
    if not request.user.is_authenticated:
        return redirect('user_login')
    return render(request,'tracker/home.html')
def logbook(request):
    #workouts = Workout.objects.all().order_by('-created_at')
    #workouts = Workout.objects.all().prefetch_related('exercises')
    workouts = Workout.objects.all().filter(user=request.user).prefetch_related('exercises').order_by('-created_at')
    #exercises = Exercise.objects.all()
    return render(request, 'tracker/logbook.html', {'workouts': workouts})#'exercises':exercises})

def time_to_seconds(time_str):
    try:
        h, m, s = map(int, time_str.strip().split(":"))
        return int(timedelta(hours=h, minutes=m, seconds=s).total_seconds())
    except:
        return 0

from django.utils import timezone
from .models import Workout, Exercise

def save_workout(request):
    if request.method == 'POST':
        workout_name = request.POST.get('name')
        total_duration = int(request.POST.get('total_duration', 0))  # 🕒 get workout duration

        exercises_data = zip(
            request.POST.getlist('exercise_name[]'),
            request.POST.getlist('reps[]'),
            request.POST.getlist('weight[]'),
            request.POST.getlist('duration[]')
        )
        if not workout_name:
            return render(request, 'tracker/add_workout.html', {
                'error': 'Workout name is required'
            })
        workout = Workout.objects.create(
            user=request.user,
            name=workout_name,
            duration=total_duration,
            created_at=timezone.now()
        )
        for name, reps, weight, duration in exercises_data:
            if name.strip():
                Exercise.objects.create(
                    workout=workout,
                    exercise_name=name,
                    reps=reps,
                    weight=weight,
                    duration=int(duration) 
                )

        request.session['workout_saved'] = True

        return render(request, 'tracker/workout_saved.html', {
            'workout': workout,
            'exercises': workout.exercises.all()
        })

    return render(request, 'tracker/add_workout.html')




from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import UserProfile
from .forms import UserProfileForm

@login_required
def profile_view(request):
    user = request.user
    profile, _ = UserProfile.objects.get_or_create(user=user)

    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect('profile')  # Redirect to refresh & show saved image
    else:
        form = UserProfileForm(instance=profile)

    return render(request, 'tracker/profile.html', {
        'form': form,
        'user_profile': profile,
    })
def user_metrics(request):
    user_profile = UserProfile.objects.get(user=request.user)

    favorite=(
        Exercise.objects.filter(workout__user=request.user)
        .values('name')
        .annotate(count=Count('id'))
        .order_by('-count')
        .first()
    )
    favorite_exercise = favorite['name'] if favorite else "No exercises yet"
    height = float(user_profile.height or 0)
    feet = int(height // 30.48)
    inches = int((height % 30.48) / 2.54)

    context = {
        'user_profile': user_profile,
        'favorite_exercise': favorite_exercise,
        'height_ft': feet,
        'height_in': inches,
    }
    return render(request, 'tracker/user_metrics.html', context)


from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import ExerciseLibrary
from .serializers import ExerciseLibrarySerializer
@api_view(['GET'])
def exercise_by_category(request):
    categories=ExerciseLibrary.objects.values_list('category',flat=True).distinct()
    data={}
    
    for category in categories:
        exercises=ExerciseLibrary.objects.filter(category=category)
        serializer=ExerciseLibrarySerializer(exercises,many=True)
        data[category]=serializer.data
    return Response(data)

import requests
from django import urls

from django.http import JsonResponse


@api_view(['GET'])
def exercise_by_category(request):
    data={}
    categories=ExerciseLibrary.objects.values_list('body_part',flat=True).distinct()
    for body_part in categories:
        exercises=ExerciseLibrary.objects.filter(body_part=body_part)
        serializer=ExerciseLibrarySerializer(exercises,many=True,context={'request':request})
        data[body_part]=serializer.data
    return Response(data)    

"""def exercise_picker(request):
    categories = ExerciseLibrary.objects.values_list('body_part', flat=True).distinct()
    data = {}
    for body_part in categories:
        exercises = ExerciseLibrary.objects.filter(body_part=body_part)
        data[body_part] = exercises
   
    return render(request, 'tracker/add_workout/exercise_picker.html', {'data': data,'exercises':exercises})       """
def exercise_picker(request):
    categories = ExerciseLibrary.objects.values_list('body_part', flat=True).distinct()
    data = {}
    for body_part in categories:
        exercises = ExerciseLibrary.objects.filter(body_part=body_part)
        data[body_part] = exercises
    return render(request, 'tracker/add_workout/exercise_picker.html', {'data': data})


from urllib.parse import urlencode
from django.shortcuts import render, redirect
def select_exercise(request):
    if request.method == 'POST':
        exercise_name = request.POST.get('name')
        img = request.POST.get('img')
        equipment = request.POST.get('equipment')
        difficulty = request.POST.get('difficulty')

        selected_exercises = request.session.get('selected_exercises', [])

        for ex in selected_exercises:
            if ex['name'] == exercise_name:
                break
        else:
            selected_exercises.append({
                'name': exercise_name,
                'img': img,
                'equipment': equipment,
                'difficulty': difficulty,
                'sets': 1,
                'reps': 0,
                'weight': 0,
                'duration': 0,
            })

        request.session['selected_exercises'] = selected_exercises

      
        params = urlencode({'exercise': exercise_name})
        return redirect(f'/add_workout/?{params}')

def get_exercise_from_session(request):
    name = request.GET.get('name')
    selected = request.session.get('selected_exercises', [])
    for ex in selected:
        if ex['name'] == name:
            return JsonResponse(ex)
    return JsonResponse({'error': 'Not found'}, status=404)