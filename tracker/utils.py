from rest_framework_simplejwt.tokens import RefreshToken

def get_tokens_for_user(user):
    refresh=RefreshToken.for_user(user)
    return str(refresh.access_token)

def generate_password_reset_token(user):
    refresh = RefreshToken.for_user(user)
    return str(refresh.access_token)


import random

def generate_otp():
    return str(random.randint(100000, 999999))