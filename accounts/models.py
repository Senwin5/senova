
import uuid

from django.conf import settings
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone

class User(AbstractUser):
    """
    SENOVA custom user model.
    Handles account identity and authentication.
    """

    class Gender(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    # Username can be repeated
    username = models.CharField(
        max_length=150,
        unique=False,
        blank=True
    )

    # Email must be unique
    email = models.EmailField(
        unique=True,
        db_index=True
    )

    firebase_uid = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True
    )

    gender = models.CharField(
        max_length=20,
        choices=Gender.choices,
        blank=True
    )

    date_of_birth = models.DateField(
        null=True,
        blank=True
    )

    is_email_verified = models.BooleanField(
        default=False
    )

    is_banned = models.BooleanField(
        default=False
    )

    banned_reason = models.TextField(
        blank=True
    )

    last_seen = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def __str__(self):
        return self.email

    class Meta:
        ordering = ["-date_joined"]


class OTPVerification(models.Model):
    """
    Handles email OTP verification.
    Only a hashed OTP should be stored.
    """

    class Purpose(models.TextChoices):
        REGISTRATION = "registration", "Registration"
        LOGIN = "login", "Login"
        PASSWORD_RESET = "password_reset", "Password Reset"
        EMAIL_CHANGE = "email_change", "Email Change"

    class Channel(models.TextChoices):
        EMAIL = "email", "Email"
        SMS = "sms", "SMS"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="otp_verifications",
        null=True,
        blank=True
    )

    destination = models.CharField(
        max_length=255
    )

    channel = models.CharField(
        max_length=10,
        choices=Channel.choices
    )

    purpose = models.CharField(
        max_length=20,
        choices=Purpose.choices
    )

    code_hash = models.CharField(
        max_length=255
    )

    expires_at = models.DateTimeField()

    is_used = models.BooleanField(
        default=False
    )

    attempts = models.PositiveSmallIntegerField(
        default=0
    )

    max_attempts = models.PositiveSmallIntegerField(
        default=5
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def is_expired(self):
        return timezone.now() >= self.expires_at

    def is_valid(self):
        return (
            not self.is_used
            and not self.is_expired()
            and self.attempts < self.max_attempts
        )

    def __str__(self):
        return f"{self.destination} - {self.purpose}"

    class Meta:
        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["destination", "purpose"]
            ),
            models.Index(
                fields=["expires_at"]
            ),
        ]


class DeviceToken(models.Model):
    """
    Stores devices registered for SENOVA push notifications.
    """

    class Platform(models.TextChoices):
        ANDROID = "android", "Android"
        IOS = "ios", "iOS"
        WEB = "web", "Web"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="devices"
    )

    token = models.TextField(
        unique=True
    )

    platform = models.CharField(
        max_length=10,
        choices=Platform.choices
    )

    device_name = models.CharField(
        max_length=150,
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    last_used = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"{self.user.email} - {self.platform}"

    class Meta:
        ordering = ["-created_at"]


class FCMDevice(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="fcm_devices"
    )

    token = models.TextField(unique=True)

    device_type = models.CharField(
        max_length=20,
        choices=[
            ("android", "Android"),
            ("ios", "iOS"),
        ],
        default="android"
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user} - {self.device_type}"