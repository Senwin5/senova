
from django.urls import path



from .views import (
    CompleteProfileView,
    GoogleLoginView,
    RegisterFCMTokenView,
    RegisterView,
    OTPRequestView,
    OTPVerifyView,
    LoginView,
    RefreshTokenView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    UserProfileView,
    DeviceTokenRegisterView,
    DeviceTokenDeleteView,
)


app_name = "accounts"


urlpatterns = [

    # USER REGISTRATION
    path(
        "register/",
        RegisterView.as_view(),
        name="register",
    ),

    # EMAIL OTP
    path(
        "otp/request/",
        OTPRequestView.as_view(),
        name="otp-request",
    ),

    path(
        "otp/verify/",
        OTPVerifyView.as_view(),
        name="otp-verify",
    ),

    # LOGIN AND JWT
    path(
        "login/",
        LoginView.as_view(),
        name="login",
    ),

    path(
        "token/refresh/",
        RefreshTokenView.as_view(),
        name="token-refresh",
    ),

    # PASSWORD RESET
    path(
        "password-reset/",
        PasswordResetRequestView.as_view(),
        name="password-reset",
    ),

    path(
        "password-reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),

    # USER PROFILE
    path(
    "account-profile/",
    UserProfileView.as_view(),
    name="account-profile",
    ),

    path(
        "google-login/",
        GoogleLoginView.as_view(),
        name="google-login",
    ),

    # DEVICE MANAGEMENT
    path(
        "devices/register/",
        DeviceTokenRegisterView.as_view(),
        name="device-register",
    ),

    path(
        "devices/remove/",
        DeviceTokenDeleteView.as_view(),
        name="device-remove",
    ),

    path(
    "fcm/register/",
    RegisterFCMTokenView.as_view(),
    name="register-fcm-token",
),

    path(
        'profile/complete/',
        CompleteProfileView.as_view(),
        name='complete-profile'
    ),

    
]
