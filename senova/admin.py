
from django.contrib import admin

from .models import (

    Profile,
    ProfilePhoto,
    Interest,
    UserInterest,
    DatingPreference,
    UserLocation,
    ProfileView,
    Swipe,
    Match,
    Conversation,
    ConversationParticipant,
    Message,
    MessageAttachment,
    SubscriptionPlan,
    Subscription,
    PaymentTransaction,
    UserEntitlement,
    ProfileBoost,
    Notification,
    UserBlock,
    UserReport,
    VerificationRequest,
)


# ============================================================
# PROFILES
# ============================================================

class ProfilePhotoInline(admin.TabularInline):
    model = ProfilePhoto
    extra = 0
    fields = (
        "image",
        "is_primary",
        "position",
        "is_approved",
        "created_at",
    )
    readonly_fields = ("created_at",)


class UserInterestInline(admin.TabularInline):
    model = UserInterest
    extra = 0
    autocomplete_fields = ("interest",)
    readonly_fields = ("created_at",)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = (
        "display_name",
        "user",
        "gender",
        "relationship_goal",
        "city",
        "is_visible",
        "is_verified",
        "created_at",
    )

    list_filter = (
        "gender",
        "relationship_goal",
        "is_visible",
        "is_verified",
    )

    search_fields = (
        "display_name",
        "user__email",
        "user__username",
        "city",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    autocomplete_fields = ("user",)

    inlines = (
        ProfilePhotoInline,
        UserInterestInline,
    )

    list_per_page = 30
    date_hierarchy = "created_at"


@admin.register(ProfilePhoto)
class ProfilePhotoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "profile",
        "is_primary",
        "position",
        "is_approved",
        "created_at",
    )

    list_filter = (
        "is_primary",
        "is_approved",
    )

    search_fields = (
        "profile__display_name",
        "profile__user__email",
    )

    autocomplete_fields = ("profile",)

    readonly_fields = (
        "id",
        "created_at",
    )

    list_per_page = 30


@admin.register(Interest)
class InterestAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "icon",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_active",
        "category",
    )

    search_fields = (
        "name",
        "category",
    )

    readonly_fields = (
        "id",
        "created_at",
    )

    list_editable = ("is_active",)


@admin.register(UserInterest)
class UserInterestAdmin(admin.ModelAdmin):
    list_display = (
        "profile",
        "interest",
        "created_at",
    )

    search_fields = (
        "profile__display_name",
        "profile__user__email",
        "interest__name",
    )

    autocomplete_fields = (
        "profile",
        "interest",
    )

    readonly_fields = (
        "id",
        "created_at",
    )


@admin.register(DatingPreference)
class DatingPreferenceAdmin(admin.ModelAdmin):
    list_display = (
        "profile",
        "interested_in",
        "min_age",
        "max_age",
        "max_distance_km",
        "updated_at",
    )

    list_filter = (
        "interested_in",
    )

    search_fields = (
        "profile__display_name",
        "profile__user__email",
    )

    autocomplete_fields = ("profile",)

    readonly_fields = (
        "id",
        "updated_at",
    )


# ============================================================
# DISCOVERY AND LOCATION
# ============================================================

@admin.register(UserLocation)
class UserLocationAdmin(admin.ModelAdmin):
    list_display = (
        "profile",
        "city",
        "country",
        "latitude",
        "longitude",
        "location_updated_at",
    )

    list_filter = (
        "city",
        "country",
    )

    search_fields = (
        "profile__display_name",
        "profile__user__email",
        "city",
        "country",
    )

    autocomplete_fields = ("profile",)

    readonly_fields = (
        "id",
        "location_updated_at",
    )


@admin.register(ProfileView)
class ProfileViewAdmin(admin.ModelAdmin):
    list_display = (
        "viewer",
        "viewed_profile",
        "viewed_at",
    )

    search_fields = (
        "viewer__display_name",
        "viewed_profile__display_name",
        "viewer__user__email",
        "viewed_profile__user__email",
    )

    autocomplete_fields = (
        "viewer",
        "viewed_profile",
    )

    readonly_fields = (
        "id",
        "viewed_at",
    )

    date_hierarchy = "viewed_at"


# ============================================================
# MATCHING AND SWIPES
# ============================================================

@admin.register(Swipe)
class SwipeAdmin(admin.ModelAdmin):
    list_display = (
        "swiper",
        "swiped_profile",
        "action",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "action",
        "created_at",
    )

    search_fields = (
        "swiper__display_name",
        "swiped_profile__display_name",
        "swiper__user__email",
        "swiped_profile__user__email",
    )

    autocomplete_fields = (
        "swiper",
        "swiped_profile",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    date_hierarchy = "created_at"


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user_one",
        "user_two",
        "is_active",
        "matched_at",
        "unmatched_at",
    )

    list_filter = (
        "is_active",
        "matched_at",
    )

    search_fields = (
        "user_one__display_name",
        "user_two__display_name",
        "user_one__user__email",
        "user_two__user__email",
    )

    autocomplete_fields = (
        "user_one",
        "user_two",
    )

    readonly_fields = (
        "id",
        "matched_at",
    )

    date_hierarchy = "matched_at"



# ============================================================
# MESSAGING
# ============================================================

class ConversationParticipantInline(admin.TabularInline):
    model = ConversationParticipant
    extra = 0

    autocomplete_fields = ("profile",)

    readonly_fields = (
        "joined_at",
        "last_read_at",
    )


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "match",
        "is_active",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "is_active",
        "created_at",
    )

    search_fields = (
        "id",
        "match__user_one__display_name",
        "match__user_two__display_name",
    )

    autocomplete_fields = ("match",)

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    inlines = (ConversationParticipantInline,)


@admin.register(ConversationParticipant)
class ConversationParticipantAdmin(admin.ModelAdmin):
    list_display = (
        "conversation",
        "profile",
        "is_active",
        "joined_at",
        "last_read_at",
    )

    list_filter = (
        "is_active",
        "joined_at",
    )

    search_fields = (
        "profile__display_name",
        "profile__user__email",
        "conversation__id",
    )

    autocomplete_fields = (
        "conversation",
        "profile",
    )

    readonly_fields = (
        "id",
        "joined_at",
    )


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "conversation",
        "sender",
        "message_type",
        "is_edited",
        "is_deleted",
        "sent_at",
    )

    list_filter = (
        "message_type",
        "is_edited",
        "is_deleted",
        "sent_at",
    )

    search_fields = (
        "content",
        "sender__display_name",
        "sender__user__email",
        "conversation__id",
    )

    autocomplete_fields = (
        "conversation",
        "sender",
        "reply_to",
    )

    readonly_fields = (
        "id",
        "sent_at",
        "edited_at",
    )

    date_hierarchy = "sent_at"


@admin.register(MessageAttachment)
class MessageAttachmentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "message",
        "attachment_type",
        "file_name",
        "file_size",
        "uploaded_at",
    )

    list_filter = (
        "attachment_type",
        "uploaded_at",
    )

    search_fields = (
        "file_name",
        "message__content",
        "message__conversation__id",
    )

    autocomplete_fields = ("message",)

    readonly_fields = (
        "id",
        "uploaded_at",
    )


# ============================================================
# PREMIUM AND SUBSCRIPTIONS
# ============================================================

@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "price",
        "currency",
        "billing_period",
        "duration_days",
        "is_active",
        "created_at",
    )

    list_filter = (
        "billing_period",
        "currency",
        "is_active",
    )

    search_fields = (
        "name",
        "description",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    list_editable = ("is_active",)


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "plan",
        "status",
        "starts_at",
        "expires_at",
        "auto_renew",
        "created_at",
    )

    list_filter = (
        "status",
        "auto_renew",
        "created_at",
    )

    search_fields = (
        "user__email",
        "user__username",
        "plan__name",
    )

    autocomplete_fields = (
        "user",
        "plan",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    date_hierarchy = "created_at"


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = (
        "reference",
        "user",
        "provider",
        "amount",
        "currency",
        "status",
        "paid_at",
        "created_at",
    )

    list_filter = (
        "provider",
        "status",
        "currency",
        "created_at",
    )

    search_fields = (
        "reference",
        "provider_transaction_id",
        "user__email",
    )

    autocomplete_fields = (
        "user",
        "subscription",
    )

    readonly_fields = (
        "id",
        "reference",
        "provider_transaction_id",
        "amount",
        "currency",
        "payment_metadata",
        "paid_at",
        "created_at",
        "updated_at",
    )

    date_hierarchy = "created_at"


@admin.register(UserEntitlement)
class UserEntitlementAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "feature_code",
        "feature_name",
        "is_active",
        "starts_at",
        "expires_at",
    )

    list_filter = (
        "is_active",
        "feature_code",
    )

    search_fields = (
        "user__email",
        "feature_code",
        "feature_name",
    )

    autocomplete_fields = ("user",)

    readonly_fields = (
        "id",
        "created_at",
    )


@admin.register(ProfileBoost)
class ProfileBoostAdmin(admin.ModelAdmin):
    list_display = (
        "profile",
        "payment",
        "status",
        "starts_at",
        "expires_at",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "profile__display_name",
        "profile__user__email",
        "payment__reference",
    )

    autocomplete_fields = (
        "profile",
        "payment",
    )

    readonly_fields = (
        "id",
        "created_at",
    )


# ============================================================
# NOTIFICATIONS
# ============================================================

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "recipient",
        "actor",
        "notification_type",
        "title",
        "is_read",
        "created_at",
    )

    list_filter = (
        "notification_type",
        "is_read",
        "created_at",
    )

    search_fields = (
        "recipient__user__email",
        "recipient__user__username",
        "title",
        "message",
    )

    autocomplete_fields = (
        "recipient",
        "actor",
        "related_match",
    )

    readonly_fields = (
        "id",
        "created_at",
    )

    date_hierarchy = "created_at"


# ============================================================
# MODERATION AND SAFETY
# ============================================================

@admin.register(UserBlock)
class UserBlockAdmin(admin.ModelAdmin):
    list_display = (
        "blocker",
        "blocked",
        "reason",
        "created_at",
    )

    search_fields = (
        "blocker__display_name",
        "blocked__display_name",
        "blocker__user__email",
        "blocked__user__email",
    )

    autocomplete_fields = (
        "blocker",
        "blocked",
    )

    readonly_fields = (
        "id",
        "created_at",
    )

    date_hierarchy = "created_at"


@admin.register(UserReport)
class UserReportAdmin(admin.ModelAdmin):
    list_display = (
        "reporter",
        "reported_user",
        "reason",
        "status",
        "reviewed_at",
        "created_at",
    )

    list_filter = (
        "reason",
        "status",
        "created_at",
    )

    search_fields = (
        "reporter__display_name",
        "reported_user__display_name",
        "reporter__user__email",
        "reported_user__user__email",
        "description",
    )

    autocomplete_fields = (
        "reporter",
        "reported_user",
    )

    readonly_fields = (
        "id",
        "created_at",
    )

    date_hierarchy = "created_at"


@admin.register(VerificationRequest)
class VerificationRequestAdmin(admin.ModelAdmin):
    list_display = (
        "profile",
        "verification_type",
        "status",
        "reviewed_at",
        "created_at",
    )

    list_filter = (
        "verification_type",
        "status",
        "created_at",
    )

    search_fields = (
        "profile__display_name",
        "profile__user__email",
    )

    autocomplete_fields = ("profile",)

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    date_hierarchy = "created_at"



from .models import (
    BlueprintQuestion,
    ConnectionBlueprint,
    BlueprintAnswer,
    BlueprintCompatibility,
)


@admin.register(BlueprintQuestion)
class BlueprintQuestionAdmin(admin.ModelAdmin):
    list_display = (
        "question",
        "category",
        "answer_type",
        "is_required",
        "is_active",
        "display_order",
    )

    list_filter = ("category", "answer_type", "is_active")

    search_fields = ("question", "key")

    ordering = ("category", "display_order")


@admin.register(ConnectionBlueprint)
class ConnectionBlueprintAdmin(admin.ModelAdmin):
    list_display = (
        "profile",
        "is_completed",
        "completed_at",
        "updated_at",
    )

    list_filter = ("is_completed",)
    search_fields = ("profile__display_name",)


@admin.register(BlueprintAnswer)
class BlueprintAnswerAdmin(admin.ModelAdmin):
    list_display = ("blueprint", "question", "updated_at")
    search_fields = ("question__key", "blueprint__profile__display_name")


@admin.register(BlueprintCompatibility)
class BlueprintCompatibilityAdmin(admin.ModelAdmin):
    list_display = (
        "profile_one",
        "profile_two",
        "score",
        "calculated_at",
    )

    ordering = ("-score",)
