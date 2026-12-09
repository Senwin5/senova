
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import FCMDevice, User, OTPVerification, DeviceToken


@admin.register(User)
class UserAdmin(BaseUserAdmin):

    list_display = (
        "email",
        "username",
        "phone_number",
        "gender",
        "is_email_verified",
        "is_active",
        "is_banned",
        "date_joined",
    )

    list_filter = (
        "gender",
        "is_email_verified",
        "is_phone_verified",
        "is_active",
        "is_banned",
        "is_staff",
        "is_superuser",
    )

    search_fields = (
        "email",
        "username",
        "phone_number",
    )

    ordering = ("-date_joined",)

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
        "last_login",
        "date_joined",
    )

    fieldsets = (
        ("Account Information", {
            "fields": (
                "id",
                "username",
                "email",
                "password",
            )
        }),

        ("Personal Information", {
            "fields": (
                "phone_number",
                "gender",
                "date_of_birth",
            )
        }),

        ("Verification", {
            "fields": (
                "is_email_verified",
                "is_phone_verified",
            )
        }),

        ("Account Status", {
            "fields": (
                "is_active",
                "is_banned",
                "banned_reason",
                "last_seen",
            )
        }),

        ("Permissions", {
            "fields": (
                "is_staff",
                "is_superuser",
                "groups",
                "user_permissions",
            )
        }),

        ("Important Dates", {
            "fields": (
                "last_login",
                "date_joined",
                "created_at",
                "updated_at",
            )
        }),
    )

    add_fieldsets = (
        ("Create SENOVA Account", {
            "classes": ("wide",),
            "fields": (
                "username",
                "email",
                "phone_number",
                "password1",
                "password2",
                "is_staff",
                "is_active",
            ),
        }),
    )


@admin.register(OTPVerification)
class OTPVerificationAdmin(admin.ModelAdmin):

    list_display = (
        "destination",
        "channel",
        "purpose",
        "user",
        "attempts",
        "max_attempts",
        "is_used",
        "expires_at",
        "created_at",
    )

    list_filter = (
        "channel",
        "purpose",
        "is_used",
    )

    search_fields = (
        "destination",
        "user__email",
    )

    readonly_fields = (
        "id",
        "code_hash",
        "created_at",
    )

    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False


@admin.register(DeviceToken)
class DeviceTokenAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "platform",
        "device_name",
        "is_active",
        "last_used",
        "created_at",
    )

    list_filter = (
        "platform",
        "is_active",
    )

    search_fields = (
        "user__email",
        "device_name",
    )

    readonly_fields = (
        "id",
        "token",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)



@admin.register(FCMDevice)
class FCMDeviceAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "device_type",
        "is_active",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "device_type",
        "is_active",
        "created_at",
    )

    search_fields = (
        "user__email",
        "user__username",
        "token",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)


