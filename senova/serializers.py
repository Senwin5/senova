
from datetime import date

from rest_framework import serializers

from .models import (
    Block,
    BlueprintAnswer,
    BlueprintCompatibility,
    BlueprintQuestion,
    ConnectionBlueprint,
    Conversation,
    Message,
    Profile,
    ProfilePhoto,
    Interest,
    ProfileView,
    Swipe,
    UserInterest,
    DatingPreference,
    UserLocation,
    Complexion,
    Match,
    Report,
    Notification,
)


# ============================================================
# PROFILE PHOTOS
# ============================================================

class ProfilePhotoSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProfilePhoto
        fields = [
            "id",
            "image",
            "is_primary",
            "position",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
        ]
        

# ============================================================
# INTERESTS
# ============================================================

class InterestSerializer(serializers.ModelSerializer):

    class Meta:
        model = Interest
        fields = [
            "id",
            "name",
            "category",
            "icon",
        ]


class UserInterestSerializer(serializers.ModelSerializer):

    interest = InterestSerializer(read_only=True)

    class Meta:
        model = UserInterest
        fields = [
            "id",
            "interest",
            "created_at",
        ]


# ============================================================
# USER LOCATION
# ============================================================

class UserLocationSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserLocation
        fields = [
            "id",
            "latitude",
            "longitude",
            "city",
            "country",
            "location_updated_at",
        ]

        read_only_fields = [
            "id",
            "location_updated_at",
        ]

    def validate_latitude(self, value):
        if value is not None and not -90 <= value <= 90:
            raise serializers.ValidationError(
                "Latitude must be between -90 and 90."
            )
        return value

    def validate_longitude(self, value):
        if value is not None and not -180 <= value <= 180:
            raise serializers.ValidationError(
                "Longitude must be between -180 and 180."
            )
        return value


# ============================================================
# DATING PREFERENCES
# ============================================================

class DatingPreferenceSerializer(serializers.ModelSerializer):

    class Meta:
        model = DatingPreference
        fields = [
            "id",
            "interested_in",
            "preferred_height",
            "preferred_complexions",
            "min_age",
            "max_age",
            "max_distance_km",
            "is_completed",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "is_completed",
            "updated_at",
        ]

    def validate(self, attrs):

        min_age = attrs.get(
            "min_age",
            getattr(self.instance, "min_age", 18)
        )

        max_age = attrs.get(
            "max_age",
            getattr(self.instance, "max_age", 35)
        )

        if min_age < 18:
            raise serializers.ValidationError({
                "min_age": "Dating preferences must start at age 18."
            })

        if min_age > max_age:
            raise serializers.ValidationError({
                "max_age": (
                    "Maximum age must be greater than or equal "
                    "to minimum age."
                )
            })

        complexions = attrs.get(
            "preferred_complexions",
            getattr(self.instance, "preferred_complexions", [])
        )

        if (
            not isinstance(complexions, list)
            or not all(isinstance(item, str) for item in complexions)
        ):
            raise serializers.ValidationError({
                "preferred_complexions": (
                    "Provide a list of valid complexion values."
                )
            })

        valid_complexions = {
            value for value, label in Complexion.choices
        }

        invalid = set(complexions) - valid_complexions

        if invalid:
            raise serializers.ValidationError({
                "preferred_complexions": (
                    f"Invalid complexion values: {', '.join(invalid)}"
                )
            })

        return attrs


# ============================================================
# PROFILE
# ============================================================

class ProfileSerializer(serializers.ModelSerializer):

    photos = ProfilePhotoSerializer(
        many=True,
        read_only=True
    )

    interests = serializers.SerializerMethodField()
    i_liked = serializers.SerializerMethodField()

    dating_preference = DatingPreferenceSerializer(
        read_only=True
    )

    location = UserLocationSerializer(
        read_only=True
    )

    date_of_birth = serializers.SerializerMethodField()

    age = serializers.SerializerMethodField()

    is_profile_complete = serializers.BooleanField(
        read_only=True
    )

    class Meta:
        model = Profile

        fields = [
            "id",
            "display_name",
            "bio",
            "gender",
            "date_of_birth",
            "age",
            "relationship_goal",
            "nationality",
            "state",
            "city",
            "complexion",
            "occupation",
            "education",
            "height_cm",
            "is_profile_complete",
            "is_visible",
            "is_verified",
            "i_liked",
            "photos",
            "interests",
            "dating_preference",
            "location",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "date_of_birth",
            "age",
            "is_profile_complete",
            "is_verified",
            "created_at",
            "updated_at",
        ]


    def get_i_liked(self, obj):

        request = self.context.get("request")

        if not request or not request.user.is_authenticated:
            return False

        return Swipe.objects.filter(
            swiper__user=request.user,
            swiped_profile=obj,
            action=Swipe.Action.LIKE
        ).exists()

    def get_date_of_birth(self, obj):
        return getattr(obj.user, "date_of_birth", None)

    def get_age(self, obj):

        dob = getattr(obj.user, "date_of_birth", None)

        if not dob:
            return None

        today = date.today()

        return (
            today.year
            - dob.year
            - ((today.month, today.day) < (dob.month, dob.day))
        )

    def get_interests(self, obj):

        interests = Interest.objects.filter(
            interested_profiles__profile=obj,
            is_active=True
        ).distinct()

        return InterestSerializer(
            interests,
            many=True
        ).data

    def validate_height_cm(self, value):

        if value is not None and not 50 <= value <= 250:
            raise serializers.ValidationError(
                "Height must be between 50 and 250 cm."
            )

        return value

    def create(self, validated_data):

        request = self.context["request"]

        return Profile.objects.create(
            user=request.user,
            **validated_data
        )


class ProfileDiscoverySerializer(ProfileSerializer):
    pass


# ============================================================
# MATCHES
# ============================================================

class MatchSerializer(serializers.ModelSerializer):

    user_one = ProfileSerializer(read_only=True)

    user_two = ProfileSerializer(read_only=True)

    class Meta:
        model = Match

        fields = [
            "id",
            "user_one",
            "user_two",
            "is_active",
            "matched_at",
            "unmatched_at",
        ]

        read_only_fields = fields



# ============================================================
# REPORTS
# ============================================================

class ReportSerializer(serializers.ModelSerializer):

    reported_profile = serializers.PrimaryKeyRelatedField(
        read_only=True
    )

    class Meta:
        model = Report
        fields = [
            "id",
            "reported_profile",
            "reason",
            "description",
            "status",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "reported_profile",
            "status",
            "created_at",
        ]

    def validate_reason(self, value):
        valid_reasons = {
            choice[0]
            for choice in Report.Reason.choices
        }

        if value not in valid_reasons:
            raise serializers.ValidationError(
                "Invalid report reason."
            )

        return value




class ProfileViewSerializer(serializers.ModelSerializer):

    viewer = ProfileSerializer(read_only=True)

    class Meta:
        model = ProfileView
        fields = [
            "id",
            "viewer",
            "viewed_at",
        ]


class BlockSerializer(serializers.ModelSerializer):

    blocked = serializers.PrimaryKeyRelatedField(
        queryset=Profile.objects.all()
    )

    class Meta:
        model = Block
        fields = [
            "id",
            "blocked",
            "created_at",
        ]

        read_only_fields = ["id", "created_at"]




# ============================================================
# NOTIFICATIONS
# ============================================================

class NotificationSerializer(serializers.ModelSerializer):

    actor = ProfileSerializer(read_only=True)

    related_match = serializers.PrimaryKeyRelatedField(
        read_only=True
    )

    class Meta:
        model = Notification
        fields = [
            "id",
            "actor",
            "notification_type",
            "title",
            "message",
            "is_read",
            "related_match",
            "created_at",
        ]
        read_only_fields = fields


# ============================================================
# CONNECTION BLUEPRINT SERIALIZERS
# ============================================================

class BlueprintQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlueprintQuestion
        fields = [
            "id",
            "key",
            "category",
            "question",
            "answer_type",
            "options",
            "is_required",
            "display_order",
        ]
        read_only_fields = fields


class BlueprintAnswerSerializer(serializers.ModelSerializer):

    question = BlueprintQuestionSerializer(read_only=True)

    class Meta:
        model = BlueprintAnswer
        fields = [
            "id",
            "question",
            "answer",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class ConnectionBlueprintSerializer(serializers.ModelSerializer):

    answers = BlueprintAnswerSerializer(
        many=True,
        read_only=True
    )

    total_questions = serializers.SerializerMethodField()
    answered_questions = serializers.SerializerMethodField()
    completion_percentage = serializers.SerializerMethodField()

    class Meta:
        model = ConnectionBlueprint
        fields = [
            "id",
            "is_completed",
            "completed_at",
            "total_questions",
            "answered_questions",
            "completion_percentage",
            "answers",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_total_questions(self, obj):
        return BlueprintQuestion.objects.filter(
            is_active=True,
            is_required=True
        ).count()

    def get_answered_questions(self, obj):
        required_ids = BlueprintQuestion.objects.filter(
            is_active=True,
            is_required=True
        ).values_list("id", flat=True)

        return obj.answers.filter(
            question_id__in=required_ids
        ).count()

    def get_completion_percentage(self, obj):
        total = self.get_total_questions(obj)

        if total == 0:
            return 100

        answered = self.get_answered_questions(obj)

        return round((answered / total) * 100)


class BlueprintCompatibilitySerializer(serializers.ModelSerializer):

    profile_one_name = serializers.CharField(
        source="profile_one.display_name",
        read_only=True
    )

    profile_two_name = serializers.CharField(
        source="profile_two.display_name",
        read_only=True
    )

    class Meta:
        model = BlueprintCompatibility
        fields = [
            "id",
            "profile_one",
            "profile_two",
            "profile_one_name",
            "profile_two_name",
            "score",
            "breakdown",
            "calculated_at",
        ]
        read_only_fields = fields



# ============================================================
# CHAT SERIALIZERS
# ============================================================

class ChatMessageSerializer(serializers.ModelSerializer):

    sender_name = serializers.CharField(
        source="sender.display_name",
        read_only=True
    )

    reply_to = serializers.UUIDField(
        source="reply_to_id",
        read_only=True
    )

    class Meta:
        model = Message
        fields = [
            "id",
            "conversation",
            "sender",
            "sender_name",
            "message_type",
            "content",
            "reply_to",
            "is_edited",
            "is_deleted",
            "sent_at",
            "edited_at",
        ]
        read_only_fields = fields


class ChatConversationSerializer(serializers.ModelSerializer):

    other_profile = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            "id",
            "other_profile",
            "last_message",
            "unread_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_other_profile(self, obj):

        my_profile = self.context["my_profile"]

        participant = obj.participants.filter(
            is_active=True
        ).exclude(
            profile=my_profile
        ).select_related(
            "profile"
        ).first()

        if not participant:
            return None

        return ProfileSerializer(
            participant.profile,
            context=self.context
        ).data

    def get_last_message(self, obj):

        message = obj.messages.select_related(
            "sender"
        ).order_by("-sent_at").first()

        if not message:
            return None

        return ChatMessageSerializer(message).data

    def get_unread_count(self, obj):

        my_profile = self.context["my_profile"]

        participant = obj.participants.filter(
            profile=my_profile,
            is_active=True
        ).first()

        if not participant:
            return 0

        messages = obj.messages.exclude(
            sender=my_profile
        )

        if participant.last_read_at:
            messages = messages.filter(
                sent_at__gt=participant.last_read_at
            )

        return messages.count()
