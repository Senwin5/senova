
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from django.db import IntegrityError
from django.utils.text import slugify

from .firebase_auth import verify_google_id_token
from .serializers import CompleteProfileSerializer, GoogleLoginSerializer

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView


from .models import FCMDevice, User, OTPVerification, DeviceToken
from .serializers import (
    FCMTokenSerializer,
    UserRegistrationSerializer,
    UserLoginSerializer,
    OTPRequestSerializer,
    OTPVerificationSerializer,
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer,
    DeviceTokenSerializer,
    UserProfileSerializer,
)


# ==========================================
# OTP CONFIGURATION
# ==========================================

OTP_LENGTH = 6
OTP_EXPIRY_MINUTES = 5
OTP_MAX_ATTEMPTS = 5


def generate_otp():
    """Generate a cryptographically secure six-digit OTP."""
    return f"{secrets.randbelow(10 ** OTP_LENGTH):0{OTP_LENGTH}d}"


def create_and_send_otp(user, purpose):
    """
    Create a hashed OTP, invalidate previous OTPs
    for the same destination and purpose, and email it.
    """

    code = generate_otp()

    destination = user.email.lower()

    with transaction.atomic():
        OTPVerification.objects.filter(
            destination=destination,
            purpose=purpose,
            channel=OTPVerification.Channel.EMAIL,
            is_used=False,
        ).update(is_used=True)

        OTPVerification.objects.create(
            user=user,
            destination=destination,
            channel=OTPVerification.Channel.EMAIL,
            purpose=purpose,
            code_hash=make_password(code),
            expires_at=timezone.now() + timedelta(
                minutes=OTP_EXPIRY_MINUTES
            ),
            max_attempts=OTP_MAX_ATTEMPTS,
        )

    if purpose == OTPVerification.Purpose.REGISTRATION:
        subject = "Verify your SENOVA account"
        message = (
            f"Welcome to SENOVA!\n\n"
            f"Your verification code is: {code}\n\n"
            f"This code expires in {OTP_EXPIRY_MINUTES} minutes.\n"
            f"If you did not create this account, ignore this email."
        )

    elif purpose == OTPVerification.Purpose.PASSWORD_RESET:
        subject = "SENOVA password reset"
        message = (
            f"You requested a SENOVA password reset.\n\n"
            f"Your verification code is: {code}\n\n"
            f"This code expires in {OTP_EXPIRY_MINUTES} minutes.\n"
            f"If you did not request this, ignore this email."
        )

    else:
        raise ValueError("Unsupported OTP purpose.")

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[destination],
        fail_silently=False,
    )


def verify_otp(user, purpose, code):
    """
    Verify the latest valid OTP for a user.
    OTP attempts are limited.
    """

    otp = OTPVerification.objects.filter(
        user=user,
        destination=user.email.lower(),
        channel=OTPVerification.Channel.EMAIL,
        purpose=purpose,
        is_used=False,
    ).order_by("-created_at").first()

    if not otp:
        return False, "No active verification code found."

    if otp.is_expired():
        return False, "Your verification code has expired."

    if otp.attempts >= otp.max_attempts:
        return False, "Maximum verification attempts exceeded."

    otp.attempts += 1

    if not check_password(code, otp.code_hash):
        otp.save(update_fields=["attempts"])
        return False, "Incorrect verification code."

    otp.is_used = True
    otp.save(update_fields=["attempts", "is_used"])

    return True, "OTP verified successfully."


def get_tokens_for_user(user):
    """Generate JWT access and refresh tokens."""

    refresh = RefreshToken.for_user(user)

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


def generate_google_username(email):
    """
    Generate a unique username for Google registrations.
    """

    base = slugify(email.split("@")[0]) or "senova_user"

    while True:
        username = f"{base[:140]}_{secrets.token_hex(4)}"

        if not User.objects.filter(
            username__iexact=username
        ).exists():
            return username

        
# ==========================================
# 1. USER REGISTRATION
# ==========================================

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):

        serializer = UserRegistrationSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        email = serializer.validated_data["email"].lower()

        # Do not create another account for an existing email.
        existing_user = User.objects.filter(
            email__iexact=email
        ).first()

        if existing_user:
            if not existing_user.is_email_verified:
                return Response(
                    {
                        "message": (
                            "An unverified account already exists. "
                            "Request a new verification code."
                        )
                    },
                    status=status.HTTP_409_CONFLICT
                )

            return Response(
                {"message": "An account with this email already exists."},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            user = serializer.save()

            # Accounts cannot log in until email verification.
            user.is_active = False
            user.is_email_verified = False
            user.save(update_fields=[
                "is_active",
                "is_email_verified",
            ])

            create_and_send_otp(
                user,
                OTPVerification.Purpose.REGISTRATION
            )

        return Response(
            {
                "message": (
                    "Account created successfully. "
                    "Check your email for your verification code."
                ),
                "user_id": str(user.id),
                "email": user.email,
            },
            status=status.HTTP_201_CREATED
        )


# ==========================================
# 2. REQUEST / RESEND OTP
# ==========================================

class OTPRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):

        serializer = OTPRequestSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        email = serializer.validated_data["email"]
        purpose = serializer.validated_data["purpose"]

        if purpose not in (
            OTPVerification.Purpose.REGISTRATION,
            OTPVerification.Purpose.PASSWORD_RESET,
        ):
            return Response(
                {"message": "Unsupported OTP purpose."},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = User.objects.filter(
            email__iexact=email
        ).first()

        if not user:
            return Response(
                {"message": "Unable to process this request."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if purpose == OTPVerification.Purpose.REGISTRATION:
            if user.is_email_verified or user.is_active:
                return Response(
                    {"message": "This account is already verified."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        if purpose == OTPVerification.Purpose.PASSWORD_RESET:
            if not user.is_active or user.is_banned:
                return Response(
                    {"message": "Unable to process this request."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        create_and_send_otp(user, purpose)

        return Response(
            {
                "message": "Verification code sent successfully.",
                "email": user.email,
            },
            status=status.HTTP_200_OK
        )


# ==========================================
# 3. EMAIL OTP VERIFICATION
# ==========================================
class OTPVerifyView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):

        serializer = OTPVerificationSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        email = serializer.validated_data["email"]
        code = serializer.validated_data["code"]
        purpose = serializer.validated_data["purpose"]

        if purpose != OTPVerification.Purpose.REGISTRATION:
            return Response(
                {"message": "Unsupported verification purpose."},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = User.objects.filter(
            email__iexact=email
        ).first()

        if not user:
            return Response(
                {"message": "Invalid verification request."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if user.is_email_verified:
            return Response(
                {"message": "Email is already verified."},
                status=status.HTTP_400_BAD_REQUEST
            )

        success, message = verify_otp(
            user,
            purpose,
            code
        )

        if not success:
            return Response(
                {"message": message},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Activate the account after successful OTP verification.
        user.is_email_verified = True
        user.is_active = True
        user.last_login = timezone.now()
        user.last_seen = timezone.now()

        user.save(update_fields=[
            "is_email_verified",
            "is_active",
            "last_login",
            "last_seen",
        ])

        # Automatically generate JWT tokens.
        tokens = get_tokens_for_user(user)

        return Response(
            {
                "message": "Email verified successfully. You are now logged in.",
                "user": UserProfileSerializer(user).data,
                "tokens": tokens,
            },
            status=status.HTTP_200_OK
        )
    

# ==========================================
# 4. USER LOGIN
# ==========================================

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):

        serializer = UserLoginSerializer(
            data=request.data,
            context={"request": request}
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        user = serializer.validated_data["user"]

        if not user.is_email_verified:
            return Response(
                {
                    "message": "Please verify your email before logging in.",
                    "email_verified": False,
                },
                status=status.HTTP_403_FORBIDDEN
            )

        user.last_login = timezone.now()
        user.last_seen = timezone.now()

        user.save(update_fields=[
            "last_login",
            "last_seen",
        ])

        tokens = get_tokens_for_user(user)

        return Response(
            {
                "message": "Login successful.",
                "user": UserProfileSerializer(user).data,
                "tokens": tokens,
            },
            status=status.HTTP_200_OK
        )




# ==========================================
# GOOGLE AUTHENTICATION
# ==========================================

class GoogleLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):

        serializer = GoogleLoginSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        id_token = serializer.validated_data["id_token"]

        # Verify Firebase ID token.
        try:
            decoded_token = verify_google_id_token(id_token)

        except Exception:
            return Response(
                {
                    "message": "Google authentication failed. Please sign in again."
                },
                status=status.HTTP_401_UNAUTHORIZED
            )

        firebase_uid = decoded_token["uid"]
        email = decoded_token["email"].strip().lower()

        # First, find an account already linked to this Firebase UID.
        user = User.objects.filter(
            firebase_uid=firebase_uid
        ).first()

        if user:
            # Never silently change the email of a linked account.
            if user.email.lower() != email:
                return Response(
                    {
                        "message": "Google account identity mismatch."
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            if user.is_banned:
                return Response(
                    {
                        "message": "This account has been suspended."
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            if not user.is_active:
                return Response(
                    {
                        "message": "This account is inactive."
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

        else:
            # Check whether this email already belongs to
            # an existing SENOVA account.
            existing_user = User.objects.filter(
                email__iexact=email
            ).first()

            if existing_user:
                return Response(
                    {
                        "message": (
                            "An account with this email already exists. "
                            "Please sign in using your existing method "
                            "before linking Google."
                        ),
                        "account_link_required": True,
                    },
                    status=status.HTTP_409_CONFLICT
                )

            # Create a new Google-authenticated SENOVA account.
            try:
                with transaction.atomic():

                    user = User.objects.create(
                        username=generate_google_username(email),
                        email=email,
                        firebase_uid=firebase_uid,
                        is_active=True,
                        is_email_verified=True,
                    )

                    # Google accounts do not need a local password.
                    user.set_unusable_password()

                    user.save(update_fields=["password"])

            except IntegrityError:
                # Another request may have registered the same
                # email or Firebase UID concurrently.
                user = User.objects.filter(
                    firebase_uid=firebase_uid
                ).first()

                if not user or user.email.lower() != email:
                    return Response(
                        {
                            "message": (
                                "This account could not be created. "
                                "Please try signing in again."
                            )
                        },
                        status=status.HTTP_409_CONFLICT
                    )

        # Update login activity.
        user.last_login = timezone.now()
        user.last_seen = timezone.now()

        user.save(update_fields=[
            "last_login",
            "last_seen",
        ])

        # Generate SENOVA JWT tokens.
        tokens = get_tokens_for_user(user)

        return Response(
            {
                "message": "Google login successful.",
                "user": UserProfileSerializer(user).data,
                "tokens": tokens,
            },
            status=status.HTTP_200_OK
        )



class CompleteProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        serializer = CompleteProfileSerializer(data=request.data)

        if serializer.is_valid():
            request.user.date_of_birth = serializer.validated_data[
                'date_of_birth'
            ]
            request.user.save(update_fields=['date_of_birth'])

            return Response({
                'message': 'Date of birth saved successfully.',
                'date_of_birth': request.user.date_of_birth,
            }, status=status.HTTP_200_OK)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# ==========================================
# 5. REFRESH JWT TOKEN
# ==========================================

class RefreshTokenView(TokenRefreshView):
    permission_classes = [AllowAny]


# ==========================================
# 6. PASSWORD RESET REQUEST
# ==========================================

class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):

        serializer = PasswordResetRequestSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        email = serializer.validated_data["email"]

        user = User.objects.filter(
            email__iexact=email,
            is_active=True,
            is_email_verified=True,
            is_banned=False,
        ).first()

        # Generic response avoids revealing registered email addresses.
        if user:
            create_and_send_otp(
                user,
                OTPVerification.Purpose.PASSWORD_RESET
            )

        return Response(
            {
                "message": (
                    "If an eligible account exists, "
                    "a password reset code has been sent."
                )
            },
            status=status.HTTP_200_OK
        )


# ==========================================
# 7. CONFIRM PASSWORD RESET
# ==========================================

class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):

        serializer = PasswordResetConfirmSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        email = serializer.validated_data["email"]
        code = serializer.validated_data["code"]
        new_password = serializer.validated_data["new_password"]

        user = User.objects.filter(
            email__iexact=email,
            is_active=True,
            is_email_verified=True,
            is_banned=False,
        ).first()

        if not user:
            return Response(
                {"message": "Invalid password reset request."},
                status=status.HTTP_400_BAD_REQUEST
            )

        success, message = verify_otp(
            user,
            OTPVerification.Purpose.PASSWORD_RESET,
            code
        )

        if not success:
            return Response(
                {"message": message},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.set_password(new_password)
        user.save(update_fields=["password"])

        # Invalidate any remaining outstanding reset codes.
        OTPVerification.objects.filter(
            user=user,
            purpose=OTPVerification.Purpose.PASSWORD_RESET,
            is_used=False,
        ).update(is_used=True)

        return Response(
            {
                "message": "Password reset successfully. You can now log in."
            },
            status=status.HTTP_200_OK
        )


# ==========================================
# 8. AUTHENTICATED USER PROFILE
# ==========================================

class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        return Response(
            UserProfileSerializer(request.user).data,
            status=status.HTTP_200_OK
        )


# ==========================================
# 9. REGISTER DEVICE TOKEN
# ==========================================

class DeviceTokenRegisterView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = DeviceTokenSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        token = serializer.validated_data["token"]

        # A device token can belong to only one account.
        existing = DeviceToken.objects.filter(
            token=token
        ).first()

        if existing and existing.user_id != request.user.id:
            return Response(
                {"message": "This device token is already registered."},
                status=status.HTTP_409_CONFLICT
            )

        device, created = DeviceToken.objects.update_or_create(
            token=token,
            defaults={
                "user": request.user,
                "platform": serializer.validated_data["platform"],
                "device_name": serializer.validated_data.get(
                    "device_name", ""
                ),
                "is_active": True,
                "last_used": timezone.now(),
            }
        )

        return Response(
            {
                "message": (
                    "Device registered successfully."
                    if created
                    else "Device updated successfully."
                ),
                "device_id": str(device.id),
            },
            status=(
                status.HTTP_201_CREATED
                if created
                else status.HTTP_200_OK
            )
        )


# ==========================================
# 10. REMOVE DEVICE TOKEN
# ==========================================

class DeviceTokenDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):

        token = request.data.get("token")

        if not token:
            return Response(
                {"message": "Device token is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        deleted, _ = DeviceToken.objects.filter(
            user=request.user,
            token=token,
        ).delete()

        if not deleted:
            return Response(
                {"message": "Device token not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {"message": "Device removed successfully."},
            status=status.HTTP_200_OK
        )


class RegisterFCMTokenView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = FCMTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data["token"]
        device_type = serializer.validated_data["device_type"]

        device, created = FCMDevice.objects.update_or_create(
            token=token,
            defaults={
                "user": request.user,
                "device_type": device_type,
                "is_active": True,
            }
        )

        return Response(
            {
                "success": True,
                "message": "FCM token registered successfully.",
                "created": created,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )