# urls.py
from django.urls import path,include
from .import views 
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('', views.user_login, name='user_login'), 
    path('register/', views.register, name='register'),
    path('dash_board/', views.dash_board, name='dash_board'),
    #path('profile/', views.profile, name='profile'),
    #path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('add_workout/', views.add_workout, name='add_workout'),
    path('logbook/', views.logbook, name='logbook'),
    path('workout/<int:workout_id>/', views.workout_detail, name='workout_detail'),
    path('save-workout/', views.save_workout, name='save_workout'),
    path('profile/', views.profile_view, name='profile'),
        #path('api/exercises/', views.exercise_by_category, name='exercises_api'),    
    path('user_metrics/', views.user_metrics, name='user_metrics'),
    path('api/exercises/add_workout/', views.exercise_by_category, name='exercise_by_category'),
    path('add_workout/exercise_picker/', views.exercise_picker, name='exercise_picker'),
    path('select_exercise/', views.select_exercise, name='select_exercise'),
    path('api/get_exercise/', views.get_exercise_from_session, name='get_exercise'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('reset-password/', views.reset_password, name='reset-password'),
    #path('verify-email/',views.verify_email,name='email-verify'),
    #path('test-email/', views.send_test_email, name='test_email'),
    path('logout/',views.logout_view,name='logout'),
    path('verify-otp/', views.verify_registration_otp, name='verify_registration_otp'),
    path('verification-success/', views.verification_success, name='verification_success'),
    path('verify-potp/', views.verify_password_otp, name='verify_password_otp'),
    path('user_dashboard/', views.user_dashboard, name='user_dashboard'),
    path('reset-password/', views.reset_password, name='reset_password'),
    path('new_password_saved/', views.new_password_saved, name='new_password_saved'),
]+ static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)