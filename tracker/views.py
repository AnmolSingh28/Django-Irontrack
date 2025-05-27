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
            workout = Workout.objects.create(name=workout_name)

           
            exercise_names = request.POST.getlist('exercise_name')
            reps_list = request.POST.getlist('reps')
            weight_list = request.POST.getlist('weight')
            duration_list = request.POST.getlist('duration')

          
            for i in range(len(exercise_names)):
                Exercise.objects.create(
                    workout=workout,
                    name=exercise_names[i],
                    reps=reps_list[i],
                    weight=weight_list[i],
                    duration=duration_list[i]
                )
            request.session['selected_exercises'] = []
            return redirect('logbook') 

        except Exception as e:
            return render(request, 'tracker/add_workout.html', {
                'error': f"An error occurred: {str(e)}"
            })
    selected_exercises=request.session.get('selected_exercises', [])
    return render(request, 'tracker/add_workout.html', {
        'selected_exercises': selected_exercises
    })

def user_login(request):
    if request.method=="POST":
        username=request.POST['username']
        password=request.POST['password']
        user=authenticate(request,username=username,password=password)
        
        if user is not None:
            login(request,user)
            return redirect("dash_board")
        else:
            return render(request,'tracker/login.html',{'error':'Invalid username or password'})
    return render(request,'tracker/login.html')
"""
def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created successfully. You can now log in.')
            return redirect('user_login') 
    else:
        form = UserCreationForm()
    return render(request, 'tracker/register.html', {'form': form})
"""

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save(commit=False)
            user.save()

            # Save UserProfile
            profile = UserProfile.objects.create(
                user=user,
                age=form.cleaned_data['age'],
                gender=form.cleaned_data['gender'],
                height=form.cleaned_data['height'],
                weight=form.cleaned_data['weight'],
                nationality=form.cleaned_data['nationality'],
                profile_picture=form.cleaned_data.get('profile_picture')
            )

            messages.success(request, 'Account created successfully. You can now log in.')
            return redirect('user_login')
    else:
        form = CustomUserCreationForm()
    return render(request, 'tracker/register.html', {'form': form})

@login_required
def workout_detail(request, workout_id):
    workout = get_object_or_404(Workout, id=workout_id)
    print(workout.exercises.all())
    return render(request, 'tracker/workout_detail.html', {'workout': workout})

   
def dash_board(request):
    return render(request, 'tracker/dashboard.html')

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
    
@login_required
def save_workout(request):
    if request.method == 'POST':
        workout_name = request.POST.get('name')
        exercises_data = zip(
            request.POST.getlist('exercise_name[]'),
            request.POST.getlist('reps[]'),
            request.POST.getlist('weight[]'),
            request.POST.getlist('duration[]')
        )
        

        if not workout_name:
            return render(request, 'tracker/add_workout.html', {'error': 'Workout name is required'})

        workout = Workout.objects.create(user=request.user, name=workout_name, created_at=timezone.now())

        for name, reps, weight, duration in exercises_data:
            
            if name.strip():
                Exercise.objects.create(
                    workout=workout,
                    exercise_name=name,
                    reps=reps,
                    weight=weight,
                    duration=time_to_seconds(duration)
                )
        #exercises = workout.exercises.all()
       # for ex in exercises:
       
        #    ex.formatted_duration = format_duration(ex.duration)

        request.session['workout_saved'] = True
        
        workout_saved = request.session.pop('workout_saved', False)
        return render(request, 'tracker/workout_saved.html', {
            'workout': workout,
            'exercises': workout.exercises.all()
        })

    return render(request, 'tracker/add_workout.html',{'workout_saved': workout_saved})
def profile(request):
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)

    now = timezone.now()
    current_month = now.month
    current_year = now.year
    workouts = Workout.objects.filter(user=request.user, created_at__year=current_year, created_at__month=current_month)
    unique_days = workouts.values_list('created_at__date', flat=True).distinct()
    workout_days = unique_days.count()
    total_seconds = workouts.aggregate(total=Sum('exercises__duration'))['total'] or 0
    total_time = str(timedelta(seconds=total_seconds))
    day_data = []
    label_data = []
    for day in range(1, 32):
        daily_seconds = workouts.filter(created_at__day=day).aggregate(total=Sum('exercises__duration'))['total'] or 0
        scaled_minutes = (daily_seconds // 60) * 5  
        day_data.append(scaled_minutes if scaled_minutes > 0 else 1)
        label_data.append(f"{now.strftime('%b')} {day}")
    one_week_ago = now - timedelta(days=7)
    recent_workouts = workouts.filter(created_at__gte=one_week_ago)

    return render(request, 'tracker/profile.html', {
        'user_profile': user_profile,
        'workout_days': workout_days,
        'total_time': total_time,
        'workout_data': day_data,
        'workout_labels': label_data,
        'recent_workouts': recent_workouts,
    })
@login_required
def edit_profile(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        user_profile.first_name=request.POST.get('name') or user_profile.first_name
        user_profile.last_name=request.POST.get('last_name') or user_profile.last_name
        user_profile.age = request.POST.get('age') or user_profile.age
        user_profile.height = request.POST.get('height') or user_profile.height
        user_profile.weight = request.POST.get('weight') or user_profile.weight
        user_profile.gender = request.POST.get('gender') or user_profile.gender
        user_profile.nationality = request.POST.get('nationality') or user_profile.nationality

        if request.FILES.get('profile_picture'):
            user_profile.profile_picture = request.FILES['profile_picture']

        user_profile.save()
        return redirect('user_metrics')  

    return render(request, 'tracker/edit_profile.html', {'user_profile': user_profile})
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

def exercise_picker(request):
    categories = ExerciseLibrary.objects.values_list('body_part', flat=True).distinct()
    data = {}
    for body_part in categories:
        exercises = ExerciseLibrary.objects.filter(body_part=body_part)
        data[body_part] = exercises
   
    return render(request, 'tracker/add_workout/exercise_picker.html', {'data': data,'exercises':exercises})       

from django.shortcuts import render, redirect

def select_exercise(request):
    if request.method == 'POST':
        exercise = {
            'name': request.POST.get('name'),
            'img': request.POST.get('img'),
            'equipment': request.POST.get('equipment'),
            'difficulty': request.POST.get('difficulty'),
        }
        selected_exercises = request.session.get('selected_exercises', [])
        if exercise not in selected_exercises:
            selected_exercises.append(exercise)
        request.session['selected_exercises'] = selected_exercises

        return redirect('add_workout') 