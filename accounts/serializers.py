
from datetime import date

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone

from rest_framework import serializers


from .models import OTPVerification, DeviceToken


User = get_user_model()



class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    Validates new SENOVA user registration.
    Allows duplicate usernames but requires unique emails.
    """

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )

    password_confirmation = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
    )

    email = serializers.EmailField(
        required=True
    )

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "gender",
            "date_of_birth",
            "password",
            "password_confirmation",
        )
        read_only_fields = ("id",)

    def validate_email(self, value):
        value = value.strip().lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "This email address is already registered. "
                "Please use another email."
            )

        return value

    def validate_username(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Username cannot be empty."
            )

        # Duplicate usernames are allowed.
        return value

    def validate(self, attrs):
        password = attrs.get("password")
        confirmation = attrs.get("password_confirmation")

        if password != confirmation:
            raise serializers.ValidationError({
                "password_confirmation": "Passwords do not match."
            })

        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirmation")

        password = validated_data.pop("password")

        user = User(**validated_data)
        user.set_password(password)

        user.is_active = True
        user.is_email_verified = False

        user.save()

        return user



class UserLoginSerializer(serializers.Serializer):
    """
    Validates SENOVA login credentials.
    """

    email = serializers.EmailField(
        required=True
    )

    password = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
    )

    def validate(self, attrs):
        email = attrs.get("email", "").strip().lower()
        password = attrs.get("password")

        user = authenticate(
            request=self.context.get("request"),
            email=email,
            password=password,
        )

        if not user:
            raise serializers.ValidationError(
                "Invalid email or password."
            )

        if user.is_banned:
            raise serializers.ValidationError(
                "This account has been suspended."
            )

        if not user.is_active:
            raise serializers.ValidationError(
                "This account is inactive."
            )

        attrs["user"] = user

        return attrs



class OTPRequestSerializer(serializers.Serializer):
    """
    Validates requests to send an OTP.
    """

    email = serializers.EmailField(
        required=True
    )

    purpose = serializers.ChoiceField(
        choices=OTPVerification.Purpose.choices,
        default=OTPVerification.Purpose.REGISTRATION,
    )

    def validate_email(self, value):
        return value.strip().lower()


class OTPVerificationSerializer(serializers.Serializer):
    """
    Validates OTP verification requests.
    """

    email = serializers.EmailField(
        required=True
    )

    code = serializers.CharField(
        required=True,
        min_length=6,
        max_length=6,
    )

    purpose = serializers.ChoiceField(
        choices=OTPVerification.Purpose.choices,
        default=OTPVerification.Purpose.REGISTRATION,
    )

    def validate_email(self, value):
        return value.strip().lower()

    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError(
                "OTP must contain only numbers."
            )

        return value


class PasswordResetRequestSerializer(serializers.Serializer):
    """
    Validates password reset OTP requests.
    """

    email = serializers.EmailField(
        required=True
    )

    def validate_email(self, value):
        return value.strip().lower()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """
    Validates password reset confirmation.
    """

    email = serializers.EmailField(
        required=True
    )

    code = serializers.CharField(
        required=True,
        min_length=6,
        max_length=6,
    )

    new_password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )

    confirm_password = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
    )

    def validate_email(self, value):
        return value.strip().lower()

    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError(
                "OTP must contain only numbers."
            )

        return value

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "Passwords do not match."
            })

        return attrs


class CompleteProfileSerializer(serializers.Serializer):
    date_of_birth = serializers.DateField()

    def validate_date_of_birth(self, value):
        today = date.today()

        age = today.year - value.year
        if (today.month, today.day) < (value.month, value.day):
            age -= 1

        if age < 18:
            raise serializers.ValidationError(
                "You must be at least 18 years old."
            )

        if value > today:
            raise serializers.ValidationError(
                "Date of birth cannot be in the future."
            )

        return value

    
class DeviceTokenSerializer(serializers.ModelSerializer):
    """
    Validates device registration for push notifications.
    """

    class Meta:
        model = DeviceToken
        fields = (
            "id",
            "token",
            "platform",
            "device_name",
            "is_active",
            "last_used",
            "created_at",
        )

        read_only_fields = (
            "id",
            "is_active",
            "last_used",
            "created_at",
        )

    def validate_token(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Device token cannot be empty."
            )

        return value


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Returns basic authenticated user information.
    """

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "gender",
            "date_of_birth",
            "is_email_verified",
            "created_at",
        )

        read_only_fields = fields




# ============================================================
# FIREBASE CLOUD MESSAGING (FCM)
# ============================================================

class FCMTokenSerializer(serializers.Serializer):

    token = serializers.CharField(
        required=True,
        allow_blank=False
    )

    device_type = serializers.ChoiceField(
        choices=[
            ("android", "Android"),
            ("ios", "iOS"),
        ],
        default="android"
    )



# ============================================================
# GOOGLE AUTHENTICATION
# ============================================================

class GoogleLoginSerializer(serializers.Serializer):
    """
    Validates Firebase ID tokens supplied after Google sign-in.
    """

    id_token = serializers.CharField(
        required=True,
        write_only=True,
        allow_blank=False,
        trim_whitespace=True,
        max_length=10000,
    )

    def validate_id_token(self, value):
        if not value.strip():
            raise serializers.ValidationError(
                "Firebase ID token is required."
            )

        return value.strip()
