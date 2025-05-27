# urls.py
from django.urls import path
from .import views 
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.user_login, name='user_login'), 
    path('register/', views.register, name='register'),
    path('dash_board/', views.dash_board, name='dash_board'),
    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('add_workout/', views.add_workout, name='add_workout'),
    path('logbook/', views.logbook, name='logbook'),
    path('workout/<int:workout_id>/', views.workout_detail, name='workout_detail'),
    path('save-workout/', views.save_workout, name='save_workout'),
    #path('api/exercises/', views.exercise_by_category, name='exercises_api'),    
    path('user_metrics/', views.user_metrics, name='user_metrics'),
    path('api/exercises/add_workout/', views.exercise_by_category, name='exercise_by_category'),
    path('add_workout/exercise_picker/', views.exercise_picker, name='exercise_picker'),
    path('select_exercise/', views.select_exercise, name='select_exercise'),

]+ static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
