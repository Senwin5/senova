
from datetime import date

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import LimitOffsetPagination

from .models import (
    Profile,
    ProfilePhoto,
    Interest,
    UserInterest,
    DatingPreference,
    Swipe,
    Match,
)

from .serializers import (
    ProfileSerializer,
    ProfilePhotoSerializer,
    DatingPreferenceSerializer,
    InterestSerializer,
)


User = get_user_model()


def get_my_profile(user):
    """
    Get the existing SENOVA profile or create one
    for the currently authenticated account.
    """

    profile, created = Profile.objects.get_or_create(
        user=user,
        defaults={
            "display_name": (
                getattr(user, "username", "")
                or getattr(user, "email", "").split("@")[0]
                or "SENOVA User"
            )
        }
    )

    return profile


def years_ago(value, years):
    try:
        return value.replace(year=value.year - years)
    except ValueError:
        # Handles February 29.
        return value.replace(
            year=value.year - years,
            month=2,
            day=28
        )


# --------------------------------------------------
# MY PROFILE
# --------------------------------------------------

class MyProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_my_profile(request.user)

        serializer = ProfileSerializer(
            profile,
            context={"request": request}
        )

        return Response(serializer.data)

    def post(self, request):
        profile = get_my_profile(request.user)

        serializer = ProfileSerializer(
            profile,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def patch(self, request):
        profile = get_my_profile(request.user)

        serializer = ProfileSerializer(
            profile,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)


# --------------------------------------------------
# DATING PREFERENCES
# --------------------------------------------------

class DatingPreferenceView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_my_profile(request.user)

        preference, created = DatingPreference.objects.get_or_create(
            profile=profile
        )

        serializer = DatingPreferenceSerializer(preference)

        return Response(serializer.data)

    def post(self, request):
        profile = get_my_profile(request.user)

        preference, created = DatingPreference.objects.get_or_create(
            profile=profile
        )

        serializer = DatingPreferenceSerializer(
            preference,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)

    def patch(self, request):
        return self.post(request)


# --------------------------------------------------
# PROFILE DISCOVERY
# VERTICAL SCROLLING FEED
# --------------------------------------------------

class ProfileDiscoveryView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        my_profile = get_my_profile(request.user)

        if not my_profile.is_profile_complete:
            return Response(
                {
                    "message": "Complete your profile before discovering people."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        preference, created = DatingPreference.objects.get_or_create(
            profile=my_profile
        )

        today = date.today()

        # Exclude the current user.
        profiles = Profile.objects.filter(
            is_visible=True,
            display_name__gt="",
            gender__gt="",
            nationality__gt="",
            state__gt="",
            city__gt="",
            complexion__gt="",
            bio__gt="",
            photos__is_primary=True,
            photos__is_approved=True,
        ).exclude(
            id=my_profile.id
        ).distinct()

        # Gender filtering.
        if preference.interested_in != "everyone":
            profiles = profiles.filter(
                gender=preference.interested_in
            )

        # Age filtering using the existing User date_of_birth.
        if any(
            field.name == "date_of_birth"
            for field in User._meta.get_fields()
        ):
            minimum_dob = years_ago(
                today,
                preference.max_age + 1
            )

            maximum_dob = years_ago(
                today,
                preference.min_age
            )

            profiles = profiles.filter(
                user__date_of_birth__gt=minimum_dob,
                user__date_of_birth__lte=maximum_dob
            )

        # Complexion filtering.
        if preference.preferred_complexions:
            profiles = profiles.filter(
                complexion__in=preference.preferred_complexions
            )

        # Height filtering.
        #
        # These are initial configurable categories.
        # Adjust the boundaries to your product requirements.

        if preference.preferred_height == "short":
            profiles = profiles.filter(
                height_cm__lte=165
            )

        elif preference.preferred_height == "average":
            profiles = profiles.filter(
                height_cm__gt=165,
                height_cm__lte=180
            )

        elif preference.preferred_height == "tall":
            profiles = profiles.filter(
                height_cm__gt=180
            )

        # Don't show profiles already liked or passed.
        already_seen = Swipe.objects.filter(
            swiper=my_profile
        ).values_list(
            "swiped_profile_id",
            flat=True
        )

        profiles = profiles.exclude(
            id__in=already_seen
        ).order_by("-created_at")

        # Pagination for Flutter's infinite scrolling.
        paginator = LimitOffsetPagination()
        paginator.default_limit = 10
        paginator.max_limit = 30

        page = paginator.paginate_queryset(
            profiles,
            request,
            view=self
        )

        serializer = ProfileSerializer(
            page,
            many=True,
            context={"request": request}
        )

        return paginator.get_paginated_response(
            serializer.data
        )


# --------------------------------------------------
# PROFILE PHOTO UPLOAD
# --------------------------------------------------

class ProfilePhotoUploadView(generics.CreateAPIView):

    serializer_class = ProfilePhotoSerializer

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser
    ]

    def create(self, request, *args, **kwargs):

        profile = get_my_profile(request.user)

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        is_primary = serializer.validated_data.get(
            "is_primary",
            False
        )

        with transaction.atomic():

            if is_primary:
                profile.photos.filter(
                    is_primary=True
                ).update(is_primary=False)

            photo = serializer.save(
                profile=profile
            )

        return Response(
            ProfilePhotoSerializer(photo).data,
            status=status.HTTP_201_CREATED
        )


# --------------------------------------------------
# AVAILABLE INTERESTS
# --------------------------------------------------

class InterestListView(generics.ListAPIView):

    permission_classes = [IsAuthenticated]

    serializer_class = InterestSerializer

    queryset = Interest.objects.filter(
        is_active=True
    ).order_by("name")


# --------------------------------------------------
# SELECT USER INTERESTS
# --------------------------------------------------

class UpdateUserInterestsView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        profile = get_my_profile(request.user)

        interests = Interest.objects.filter(
            interested_profiles__profile=profile,
            is_active=True
        ).distinct()

        return Response(
            InterestSerializer(
                interests,
                many=True
            ).data
        )

    def put(self, request):

        profile = get_my_profile(request.user)

        interest_ids = request.data.get(
            "interest_ids",
            []
        )

        if not isinstance(interest_ids, list):
            return Response(
                {"error": "interest_ids must be a list."},
                status=status.HTTP_400_BAD_REQUEST
            )

        interests = Interest.objects.filter(
            id__in=interest_ids,
            is_active=True
        )

        if interests.count() != len(set(interest_ids)):
            return Response(
                {"error": "One or more interests are invalid."},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():

            UserInterest.objects.filter(
                profile=profile
            ).exclude(
                interest__in=interests
            ).delete()

            existing_ids = set(
                UserInterest.objects.filter(
                    profile=profile
                ).values_list(
                    "interest_id",
                    flat=True
                )
            )

            UserInterest.objects.bulk_create([
                UserInterest(
                    profile=profile,
                    interest=interest
                )
                for interest in interests
                if interest.id not in existing_ids
            ])

        return Response({
            "message": "Interests updated successfully.",
            "selected_count": interests.count()
        })


# --------------------------------------------------
# LIKE A PROFILE
# NO SWIPE GESTURES
# --------------------------------------------------

class LikeProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, profile_id):

        my_profile = get_my_profile(request.user)

        target = get_object_or_404(
            Profile,
            id=profile_id,
            is_visible=True
        )

        if target.id == my_profile.id:
            return Response(
                {"error": "You cannot like your own profile."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not target.is_profile_complete:
            return Response(
                {"error": "This profile is unavailable."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Save the like.
        Swipe.objects.update_or_create(
            swiper=my_profile,
            swiped_profile=target,
            defaults={
                "action": Swipe.Action.LIKE
            }
        )

        # Check whether the other person has already liked you.
        mutual_like = Swipe.objects.filter(
            swiper=target,
            swiped_profile=my_profile,
            action__in=[
                Swipe.Action.LIKE,
                Swipe.Action.SUPERLIKE
            ]
        ).exists()

        if mutual_like:

            # Order users consistently to satisfy
            # the Match model's database constraint.
            first, second = sorted(
                [my_profile, target],
                key=lambda profile: str(profile.pk)
            )

            match, created = Match.objects.get_or_create(
                user_one=first,
                user_two=second,
                defaults={
                    "is_active": True
                }
            )

            if not match.is_active:
                match.is_active = True
                match.unmatched_at = None
                match.save(
                    update_fields=[
                        "is_active",
                        "unmatched_at"
                    ]
                )

            return Response({
                "message": "It's a mutual match!",
                "is_match": True,
                "match_id": str(match.id)
            })

        return Response({
            "message": "Like sent successfully.",
            "is_match": False
        })
