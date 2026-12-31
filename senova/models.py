
import uuid

from django.conf import settings
from django.db import models
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator
)

from datetime import timedelta
from django.utils import timezone
import random
from django.db.models import Q
from decimal import Decimal
from django.contrib.auth.models import AbstractUser
import uuid
from simple_history.models import HistoricalRecords
from io import BytesIO
from PIL import Image
from cloudinary.models import CloudinaryField
from django.core.files.uploadedfile import InMemoryUploadedFile
import sys


def compress_image(image, max_size=(1024, 1024), quality=70):
    try:
        img = Image.open(image)

        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        img.thumbnail(max_size)

        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=quality)
        buffer.seek(0)

        return InMemoryUploadedFile(
            buffer,
            'ImageField',
            image.name.split('.')[0] + ".jpg",
            'image/jpeg',
            sys.getsizeof(buffer),
            None
        )
    except Exception:
        return image

    

class Complexion(models.TextChoices):
    FAIR = "fair", "Fair"
    LIGHT = "light", "Light"
    BROWN = "brown", "Brown"
    DARK = "dark", "Dark"
    

class Profile(models.Model):
    """
    Main dating profile for each SENOVA user.
    """
    class Gender(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"

    class RelationshipGoal(models.TextChoices):
        LONG_TERM = "long_term", "Long-term relationship"
        CASUAL = "casual", "Casual dating"
        FRIENDSHIP = "friendship", "Friendship"
        MARRIAGE = "marriage", "Marriage"
        NOT_SURE = "not_sure", "Not sure yet"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    display_name = models.CharField(max_length=100)
    bio = models.TextField(max_length=1000, blank=True)
    gender = models.CharField(max_length=20,choices=Gender.choices)
    relationship_goal = models.CharField(max_length=20,choices=RelationshipGoal.choices,blank=True)
    occupation = models.CharField(max_length=150, blank=True)
    education = models.CharField(max_length=150, blank=True)
    height_cm = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(50), MaxValueValidator(250)]
    )

    nationality = models.CharField( max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100,blank=True)
    complexion = models.CharField(
        max_length=20,
        choices=Complexion.choices,
        blank=True
    )

    @property
    def is_profile_complete(self):
        required_fields = [
            self.display_name,
            self.gender,
            self.nationality,
            self.state,
            self.city,
            self.complexion,
            self.bio,
        ]

        has_primary_photo = self.photos.filter(
            is_primary=True
        ).exists()

        return all(required_fields) and has_primary_photo

    is_visible = models.BooleanField(default=True)

    is_verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.display_name

    class Meta:
        ordering = ["-created_at"]



class ProfilePhoto(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="photos"
    )

    image = CloudinaryField(
        "image",
        folder="senova/profile_photos",
        blank=True,
        null=True
    )

    is_primary = models.BooleanField(default=False)

    position = models.PositiveSmallIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.profile.display_name} - Photo"



class Interest(models.Model):
    """
    Available interests users can select.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(max_length=100, unique=True)

    category = models.CharField(max_length=100, blank=True)

    icon = models.CharField(max_length=100, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["name"]


class UserInterest(models.Model):
    """
    Connects users to their selected interests.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="user_interests"
    )

    interest = models.ForeignKey(
        Interest,
        on_delete=models.CASCADE,
        related_name="interested_profiles"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["profile", "interest"],
                name="unique_profile_interest"
            )
        ]

    def __str__(self):
        return f"{self.profile} - {self.interest}"


class DatingPreference(models.Model):
    """
    Stores the kind of people a user wants to discover.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    class HeightPreference(models.TextChoices):
        SHORT = "short", "Short"
        AVERAGE = "average", "Average"
        TALL = "tall", "Tall"
        ANY = "any", "No preference"

    class GenderPreference(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"
        EVERYONE = "everyone", "Everyone"
        

    profile = models.OneToOneField(
        Profile,
        on_delete=models.CASCADE,
        related_name="dating_preference"
    )

    preferred_height = models.CharField(
        max_length=20,
        choices=HeightPreference.choices,
        default=HeightPreference.ANY
    )

    preferred_complexions = models.JSONField(
        default=list,
        blank=True
    )

    interested_in = models.CharField(
        max_length=20,
        choices=GenderPreference.choices,
        default=GenderPreference.EVERYONE
    )

    min_age = models.PositiveSmallIntegerField(
        default=18,
        validators=[MinValueValidator(18), MaxValueValidator(100)]
    )

    max_age = models.PositiveSmallIntegerField(
        default=35,
        validators=[MinValueValidator(18), MaxValueValidator(100)]
    )

    is_completed = models.BooleanField(default=False)

    max_distance_km = models.PositiveSmallIntegerField(default=50)

    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.min_age > self.max_age:
            raise ValidationError(
                "Minimum age cannot exceed maximum age."
            )

    def __str__(self):
        return f"Preferences - {self.profile.display_name}"



class UserLocation(models.Model):
    """
    Stores the user's approximate discovery location.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    profile = models.OneToOneField(
        Profile,
        on_delete=models.CASCADE,
        related_name="location"
    )

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    city = models.CharField(max_length=100, blank=True)

    country = models.CharField(max_length=100, blank=True)

    location_updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"Location - {self.profile.display_name}"


class ProfileView(models.Model):
    """
    Tracks who viewed another user's profile.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    viewer = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="profiles_viewed"
    )

    viewed_profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="profile_views"
    )

    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-viewed_at"]
        indexes = [
            models.Index(fields=["viewed_profile", "viewed_at"])
        ]

    def __str__(self):
        return f"{self.viewer} viewed {self.viewed_profile}"





class Swipe(models.Model):
    """
    Records likes and passes between users.
    """

    class Action(models.TextChoices):
        LIKE = "like", "Like"
        PASS = "pass", "Pass"
        SUPERLIKE = "superlike", "Super Like"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    swiper = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="swipes_sent"
    )

    swiped_profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="swipes_received"
    )

    action = models.CharField(
        max_length=15,
        choices=Action.choices
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["swiper", "swiped_profile"],
                name="unique_user_swipe"
            ),
            models.CheckConstraint(
                condition=~models.Q(swiper=models.F("swiped_profile")),
                name="cannot_swipe_own_profile"
            )
        ]

        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.swiper} - {self.action} - {self.swiped_profile}"


class Match(models.Model):
    """
    Represents a mutual match between two users.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user_one = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="matches_as_user_one"
    )

    user_two = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="matches_as_user_two"
    )

    is_active = models.BooleanField(default=True)

    matched_at = models.DateTimeField(auto_now_add=True)

    unmatched_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user_one", "user_two"],
                name="unique_match_pair"
            ),
            models.CheckConstraint(
                condition=models.Q(user_one__lt=models.F("user_two")),
                name="match_users_must_be_ordered"
            )
        ]

        ordering = ["-matched_at"]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.user_one_id == self.user_two_id:
            raise ValidationError("A user cannot match with themselves.")

    def save(self, *args, **kwargs):
        if self.user_one_id and self.user_two_id:
            if self.user_one_id == self.user_two_id:
                from django.core.exceptions import ValidationError
                raise ValidationError("A user cannot match with themselves.")

            if str(self.user_one_id) > str(self.user_two_id):
                self.user_one, self.user_two = self.user_two, self.user_one

        super().save(*args, **kwargs)

    def __str__(self):
        return f"Match: {self.user_one} + {self.user_two}"




class Conversation(models.Model):
    """
    Chat conversation between matched users.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    match = models.OneToOneField(
        Match,
        on_delete=models.CASCADE,
        related_name="conversation",
        null=True,
        blank=True
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Conversation {self.id}"


class ConversationParticipant(models.Model):
    """
    Users participating in a conversation.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="participants"
    )

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="conversations"
    )

    joined_at = models.DateTimeField(auto_now_add=True)

    last_read_at = models.DateTimeField(null=True, blank=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["conversation", "profile"],
                name="unique_conversation_participant"
            )
        ]

    def __str__(self):
        return f"{self.profile} in {self.conversation}"


class Message(models.Model):
    """
    Individual messages inside conversations.
    """

    class MessageType(models.TextChoices):
        TEXT = "text", "Text"
        IMAGE = "image", "Image"
        VIDEO = "video", "Video"
        AUDIO = "audio", "Audio"
        SYSTEM = "system", "System"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages"
    )

    sender = models.ForeignKey(
        Profile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_messages"
    )

    message_type = models.CharField(
        max_length=10,
        choices=MessageType.choices,
        default=MessageType.TEXT
    )

    content = models.TextField(blank=True)

    reply_to = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="replies"
    )

    is_edited = models.BooleanField(default=False)

    is_deleted = models.BooleanField(default=False)

    sent_at = models.DateTimeField(auto_now_add=True)

    edited_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["sent_at"]
        indexes = [
            models.Index(fields=["conversation", "sent_at"])
        ]

    def __str__(self):
        return f"Message - {self.id}"


class MessageAttachment(models.Model):
    """
    Images, videos and other files attached to messages.
    """

    class AttachmentType(models.TextChoices):
        IMAGE = "image", "Image"
        VIDEO = "video", "Video"
        AUDIO = "audio", "Audio"
        FILE = "file", "File"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name="attachments"
    )

    file = models.FileField(
        upload_to="senova/chat_attachments/"
    )

    attachment_type = models.CharField(
        max_length=10,
        choices=AttachmentType.choices
    )

    file_name = models.CharField(max_length=255, blank=True)

    file_size = models.PositiveBigIntegerField(default=0)

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.file_name or str(self.id)




class SubscriptionPlan(models.Model):
    """
    Available SENOVA subscription plans.
    """

    class BillingPeriod(models.TextChoices):
        MONTHLY = "monthly", "Monthly"
        QUARTERLY = "quarterly", "Quarterly"
        YEARLY = "yearly", "Yearly"
        LIFETIME = "lifetime", "Lifetime"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(max_length=100, unique=True)

    description = models.TextField(blank=True)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    currency = models.CharField(max_length=3, default="NGN")

    billing_period = models.CharField(
        max_length=15,
        choices=BillingPeriod.choices
    )

    duration_days = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    features = models.JSONField(default=list, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["price"]


class Subscription(models.Model):
    """
    A user's subscription to a SENOVA plan.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        EXPIRED = "expired", "Expired"
        CANCELLED = "cancelled", "Cancelled"
        FAILED = "failed", "Failed"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="subscriptions"
    )

    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.PROTECT,
        related_name="subscriptions"
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PENDING
    )

    starts_at = models.DateTimeField(null=True, blank=True)

    expires_at = models.DateTimeField(null=True, blank=True)

    auto_renew = models.BooleanField(default=False)

    cancelled_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.email} - {self.plan.name}"

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"])
        ]


class PaymentTransaction(models.Model):
    """
    Stores payment records from payment providers.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCESS = "success", "Successful"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"

    class Provider(models.TextChoices):
        PAYSTACK = "paystack", "Paystack"
        FLUTTERWAVE = "flutterwave", "Flutterwave"
        STRIPE = "stripe", "Stripe"
        OTHER = "other", "Other"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="payment_transactions"
    )

    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions"
    )

    provider = models.CharField(
        max_length=20,
        choices=Provider.choices
    )

    reference = models.CharField(
        max_length=255,
        unique=True
    )

    provider_transaction_id = models.CharField(
        max_length=255,
        blank=True
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    currency = models.CharField(max_length=3, default="NGN")

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PENDING
    )

    payment_metadata = models.JSONField(default=dict, blank=True)

    paid_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.reference

    class Meta:
        ordering = ["-created_at"]


class UserEntitlement(models.Model):
    """
    Features and privileges available to a user.
    Examples: unlimited likes, see who liked you.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="entitlements"
    )

    feature_code = models.CharField(max_length=100)

    feature_name = models.CharField(max_length=150)

    is_active = models.BooleanField(default=True)

    starts_at = models.DateTimeField(default=timezone.now)

    expires_at = models.DateTimeField(null=True, blank=True)

    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "feature_code"],
                name="unique_user_entitlement"
            )
        ]

    def __str__(self):
        return f"{self.user.email} - {self.feature_code}"


class ProfileBoost(models.Model):
    """
    Records profile visibility boosts.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="boosts"
    )

    payment = models.ForeignKey(
        PaymentTransaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="boosts"
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PENDING
    )

    starts_at = models.DateTimeField(null=True, blank=True)

    expires_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Boost - {self.profile.display_name}"




class Notification(models.Model):

    class Type(models.TextChoices):
        LIKE = "like", "New Like"
        MATCH = "match", "New Match"
        PROFILE_VIEW = "profile_view", "Profile View"
        MESSAGE = "message", "New Message"
        SYSTEM = "system", "System Notification"
        REPORT_UPDATE = "report_update", "Report Update"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    recipient = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="notifications"
    )

    actor = models.ForeignKey(
        Profile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications_sent"
    )

    notification_type = models.CharField(
        max_length=30,
        choices=Type.choices
    )

    title = models.CharField(max_length=150)

    message = models.CharField(max_length=500)

    is_read = models.BooleanField(default=False)

    related_match = models.ForeignKey(
        Match,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["recipient", "is_read", "created_at"]
            )
        ]

    def __str__(self):
        return f"{self.recipient} - {self.title}"




class UserBlock(models.Model):
    """
    Allows users to block other users.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    blocker = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="users_blocked"
    )

    blocked = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="blocked_by_users"
    )

    reason = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["blocker", "blocked"],
                name="unique_user_block"
            ),
            models.CheckConstraint(
                condition=~models.Q(blocker=models.F("blocked")),
                name="userblock_cannot_block_self"
            )
        ]

        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.blocker} blocked {self.blocked}"




class UserReport(models.Model):
    """
    Allows users to report inappropriate accounts.
    """

    class ReportReason(models.TextChoices):
        FAKE_PROFILE = "fake_profile", "Fake Profile"
        HARASSMENT = "harassment", "Harassment"
        ABUSE = "abuse", "Abuse"
        SCAM = "scam", "Scam"
        INAPPROPRIATE_CONTENT = "inappropriate_content", "Inappropriate Content"
        SPAM = "spam", "Spam"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        REVIEWING = "reviewing", "Under Review"
        RESOLVED = "resolved", "Resolved"
        DISMISSED = "dismissed", "Dismissed"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    reporter = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="reports_submitted"
    )

    reported_user = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="user_reports_received"
    )

    reason = models.CharField(
        max_length=30,
        choices=ReportReason.choices
    )

    description = models.TextField(blank=True)

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PENDING
    )

    admin_notes = models.TextField(blank=True)

    reviewed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["reported_user", "status"])
        ]

    def __str__(self):
        return f"Report: {self.reporter} -> {self.reported_user}"



class VerificationRequest(models.Model):
    """
    Handles identity and photo verification requests.
    """

    class VerificationType(models.TextChoices):
        PHOTO = "photo", "Photo Verification"
        IDENTITY = "identity", "Identity Verification"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="verification_requests"
    )

    verification_type = models.CharField(
        max_length=15,
        choices=VerificationType.choices
    )

    document = models.FileField(
        upload_to="senova/verification/",
        null=True,
        blank=True
    )

    selfie = CloudinaryField(
        "image",
        folder="senova/verification/selfies",
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PENDING
    )

    admin_notes = models.TextField(blank=True)

    reviewed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.profile.display_name} - {self.verification_type}"

    class Meta:
        ordering = ["-created_at"]



class Block(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    blocker = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="blocks_created"
    )

    blocked = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="blocks_received"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["blocker", "blocked"],
                name="unique_profile_block"
            ),
            models.CheckConstraint(
                condition=~models.Q(blocker=models.F("blocked")),
                name="block_cannot_block_self"
            )
        ]

        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.blocker} blocked {self.blocked}"



class Report(models.Model):

    class Reason(models.TextChoices):
        FAKE_PROFILE = "fake_profile", "Fake profile"
        HARASSMENT = "harassment", "Harassment"
        INAPPROPRIATE_CONTENT = (
            "inappropriate_content",
            "Inappropriate content"
        )
        SCAM = "scam", "Scam or fraud"
        UNDERAGE = "underage", "Underage user"
        SPAM = "spam", "Spam"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        REVIEWING = "reviewing", "Under review"
        RESOLVED = "resolved", "Resolved"
        DISMISSED = "dismissed", "Dismissed"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    reporter = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="reports_sent"
    )

    reported_profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="profile_reports_received"
    )

    reason = models.CharField(
        max_length=40,
        choices=Reason.choices
    )

    description = models.TextField(
        max_length=2000,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    admin_notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["status", "created_at"])
        ]

    def __str__(self):
        return f"Report: {self.reporter} - {self.reason}"



# ============================================================
# SENOVA CONNECTION BLUEPRINT
# ============================================================

class BlueprintQuestion(models.Model):
    """
    Questions used to understand a user's personality,
    relationship expectations, values and lifestyle.
    """

    class Category(models.TextChoices):
        PERSONALITY = "personality", "Personality"
        RELATIONSHIP = "relationship", "Relationship Goals"
        VALUES = "values", "Values and Expectations"
        LIFESTYLE = "lifestyle", "Lifestyle"
        COMMUNICATION = "communication", "Communication"
        FUTURE = "future", "Future Expectations"

    class AnswerType(models.TextChoices):
        SINGLE = "single", "Single Choice"
        MULTIPLE = "multiple", "Multiple Choice"
        TEXT = "text", "Text Answer"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    key = models.SlugField(
        max_length=100,
        unique=True
    )

    category = models.CharField(
        max_length=30,
        choices=Category.choices
    )

    question = models.CharField(max_length=500)

    answer_type = models.CharField(
        max_length=15,
        choices=AnswerType.choices,
        default=AnswerType.SINGLE
    )

    options = models.JSONField(
        default=list,
        blank=True
    )

    is_required = models.BooleanField(default=True)

    is_active = models.BooleanField(default=True)

    display_order = models.PositiveSmallIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "display_order"]

    def __str__(self):
        return f"{self.category}: {self.question}"


class ConnectionBlueprint(models.Model):
    """
    Stores a user's Connection Blueprint progress.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    profile = models.OneToOneField(
        Profile,
        on_delete=models.CASCADE,
        related_name="connection_blueprint"
    )

    is_completed = models.BooleanField(default=False)

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Blueprint - {self.profile.display_name}"


class BlueprintAnswer(models.Model):
    """
    Stores an answer to a Connection Blueprint question.

    Single choice: "serious_relationship"
    Multiple choice: ["music", "travel"]
    Text: "I value honesty and communication."
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    blueprint = models.ForeignKey(
        ConnectionBlueprint,
        on_delete=models.CASCADE,
        related_name="answers"
    )

    question = models.ForeignKey(
        BlueprintQuestion,
        on_delete=models.CASCADE,
        related_name="user_answers"
    )

    answer = models.JSONField(default=dict)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["blueprint", "question"],
                name="unique_blueprint_question_answer"
            )
        ]

    def __str__(self):
        return f"{self.blueprint.profile} - {self.question.key}"


class BlueprintCompatibility(models.Model):
    """
    Stores the latest calculated compatibility between two profiles.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    profile_one = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="blueprint_compatibilities_one"
    )

    profile_two = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="blueprint_compatibilities_two"
    )

    score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )

    breakdown = models.JSONField(default=dict, blank=True)

    calculated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["profile_one", "profile_two"],
                name="unique_blueprint_compatibility_pair"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    profile_one__lt=models.F("profile_two")
                ),
                name="blueprint_profiles_must_be_ordered"
            )
        ]

        ordering = ["-score"]

    def save(self, *args, **kwargs):
        if self.profile_one_id == self.profile_two_id:
            from django.core.exceptions import ValidationError
            raise ValidationError(
                "A profile cannot be compatible with itself."
            )

        if str(self.profile_one_id) > str(self.profile_two_id):
            self.profile_one, self.profile_two = (
                self.profile_two,
                self.profile_one
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.profile_one} + {self.profile_two}: "
            f"{self.score}%"
        )
