
from datetime import date

from rest_framework import serializers

from .models import (
    Profile,
    ProfilePhoto,
    Interest,
    UserInterest,
    DatingPreference,
    UserLocation,
)


class ProfilePhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfilePhoto
        fields = [
            "id",
            "image",
            "is_primary",
            "position",
            "is_approved",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "is_approved",
            "created_at",
        ]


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
        read_only_fields = ["id", "location_updated_at"]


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
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]

    def validate(self, attrs):
        min_age = attrs.get(
            "min_age",
            getattr(self.instance, "min_age", 18)
        )

        max_age = attrs.get(
            "max_age",
            getattr(self.instance, "max_age", 35)
        )

        if min_age > max_age:
            raise serializers.ValidationError({
                "max_age": "Maximum age must be greater than or equal to minimum age."
            })

        if min_age < 18:
            raise serializers.ValidationError({
                "min_age": "Dating preferences must start at age 18."
            })

        valid_complexions = {
            value for value, label in Profile.Complexion.choices
        }

        complexions = attrs.get(
            "preferred_complexions",
            getattr(self.instance, "preferred_complexions", [])
        )

        if not isinstance(complexions, list):
            raise serializers.ValidationError({
                "preferred_complexions": "Provide a list of complexions."
            })

        invalid = set(complexions) - valid_complexions

        if invalid:
            raise serializers.ValidationError({
                "preferred_complexions": (
                    f"Invalid complexion values: {', '.join(invalid)}"
                )
            })

        return attrs


class ProfileSerializer(serializers.ModelSerializer):
    photos = ProfilePhotoSerializer(many=True, read_only=True)

    interests = serializers.SerializerMethodField()

    dating_preference = DatingPreferenceSerializer(read_only=True)

    location = UserLocationSerializer(read_only=True)

    date_of_birth = serializers.SerializerMethodField()

    age = serializers.SerializerMethodField()

    is_profile_complete = serializers.BooleanField(read_only=True)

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
            "country",
            "complexion",
            "occupation",
            "education",
            "height_cm",
            "is_profile_complete",
            "is_visible",
            "is_verified",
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
    """
    Serializer used when displaying other users.
    """

    pass
