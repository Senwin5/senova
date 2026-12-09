
from datetime import date

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import LimitOffsetPagination

from .models import (
    Block,
    Profile,
    ProfilePhoto,
    Interest,
    UserInterest,
    DatingPreference,
    UserLocation,
    Swipe,
    Match,
    Report,
    Notification,
)

from .serializers import (
    ProfileSerializer,
    ProfilePhotoSerializer,
    DatingPreferenceSerializer,
    InterestSerializer,
    UserLocationSerializer,
    MatchSerializer,
    ReportSerializer,
    NotificationSerializer,
)


User = get_user_model()


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_my_profile(user):
    """
    Get the existing profile or create one for the
    currently authenticated account.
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
        return value.replace(
            year=value.year - years,
            month=2,
            day=28
        )


def get_ordered_profiles(profile_one, profile_two):
    """
    Return profiles in the order required by Match.
    """

    return tuple(
        sorted(
            [profile_one, profile_two],
            key=lambda profile: str(profile.pk)
        )
    )


# ============================================================
# MY PROFILE
# ============================================================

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


# ============================================================
# DATING PREFERENCES
# ============================================================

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


# ============================================================
# PROFILE DISCOVERY
# VERTICAL SCROLLING FEED
# ============================================================

class ProfileDiscoveryView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        my_profile = get_my_profile(request.user)

        if not my_profile.is_profile_complete:
            return Response(
                {
                    "message": (
                        "Complete your profile before discovering people."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        preference, created = DatingPreference.objects.get_or_create(
            profile=my_profile
        )

        today = date.today()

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

        # Exclude profiles blocked by me.
        blocked_by_me = Block.objects.filter(
            blocker=my_profile
        ).values_list(
            "blocked_id",
            flat=True
        )

        # Exclude profiles that blocked me.
        blocked_me = Block.objects.filter(
            blocked=my_profile
        ).values_list(
            "blocker_id",
            flat=True
        )

        profiles = profiles.exclude(
            id__in=blocked_by_me
        ).exclude(
            id__in=blocked_me
        )

        # Gender filtering.
        if preference.interested_in != "everyone":

            profiles = profiles.filter(
                gender=preference.interested_in
            )

        # Age filtering.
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

        # Exclude already liked or passed profiles.
        already_seen = Swipe.objects.filter(
            swiper=my_profile
        ).values_list(
            "swiped_profile_id",
            flat=True
        )

        profiles = profiles.exclude(
            id__in=already_seen
        ).order_by("-created_at")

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


# ============================================================
# PROFILE PHOTO UPLOAD
# ============================================================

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


# ============================================================
# AVAILABLE INTERESTS
# ============================================================

class InterestListView(generics.ListAPIView):

    permission_classes = [IsAuthenticated]

    serializer_class = InterestSerializer

    queryset = Interest.objects.filter(
        is_active=True
    ).order_by("name")


# ============================================================
# SELECT USER INTERESTS
# ============================================================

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

        if len(interest_ids) != len(set(interest_ids)):

            return Response(
                {"error": "Duplicate interest IDs are not allowed."},
                status=status.HTTP_400_BAD_REQUEST
            )

        interests = Interest.objects.filter(
            id__in=interest_ids,
            is_active=True
        )

        if interests.count() != len(interest_ids):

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


# ============================================================
# LIKE A PROFILE
# ============================================================

class LikeProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, profile_id):

        my_profile = get_my_profile(request.user)

        if not my_profile.is_profile_complete:

            return Response(
                {
                    "error": (
                        "Complete your profile before liking people."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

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

        # Prevent likes if either person blocked the other.
        is_blocked = Block.objects.filter(
            Q(blocker=my_profile, blocked=target) |
            Q(blocker=target, blocked=my_profile)
        ).exists()

        if is_blocked:

            return Response(
                {"error": "You cannot like this profile."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not target.is_profile_complete:

            return Response(
                {"error": "This profile is unavailable."},
                status=status.HTTP_404_NOT_FOUND
            )

        with transaction.atomic():

            Swipe.objects.update_or_create(
                swiper=my_profile,
                swiped_profile=target,
                defaults={
                    "action": Swipe.Action.LIKE
                }
            )

            mutual_like = Swipe.objects.filter(
                swiper=target,
                swiped_profile=my_profile,
                action__in=[
                    Swipe.Action.LIKE,
                    Swipe.Action.SUPERLIKE
                ]
            ).exists()

            if not mutual_like:

                return Response({
                    "message": "Like sent successfully.",
                    "is_match": False
                })

            first, second = get_ordered_profiles(
                my_profile,
                target
            )

            match, created = Match.objects.get_or_create(
                user_one=first,
                user_two=second,
                defaults={
                    "is_active": True
                }
            )

            reactivated = False

            if not match.is_active:

                match.is_active = True
                match.unmatched_at = None

                match.save(
                    update_fields=[
                        "is_active",
                        "unmatched_at"
                    ]
                )

                reactivated = True

            # Notify both users only for a new or reactivated match.
            if created or reactivated:

                Notification.objects.create(
                    recipient=my_profile,
                    actor=target,
                    notification_type=Notification.Type.MATCH,
                    title="It's a match!",
                    message=(
                        f"You and {target.display_name} "
                        "have liked each other."
                    ),
                    related_match=match
                )

                Notification.objects.create(
                    recipient=target,
                    actor=my_profile,
                    notification_type=Notification.Type.MATCH,
                    title="It's a match!",
                    message=(
                        f"You and {my_profile.display_name} "
                        "have liked each other."
                    ),
                    related_match=match
                )

        return Response({
            "message": "It's a mutual match!",
            "is_match": True,
            "match_id": str(match.id)
        })


# ============================================================
# UPDATE USER LOCATION
# PUT / PATCH
# ============================================================

class UserLocationView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        profile = get_my_profile(request.user)

        location = UserLocation.objects.filter(
            profile=profile
        ).first()

        if not location:

            return Response(
                {"message": "Location has not been added yet."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = UserLocationSerializer(location)

        return Response(serializer.data)

    def put(self, request):

        return self.update_location(
            request,
            partial=False
        )

    def patch(self, request):

        return self.update_location(
            request,
            partial=True
        )

    def update_location(self, request, partial):

        profile = get_my_profile(request.user)

        location, created = UserLocation.objects.get_or_create(
            profile=profile
        )

        serializer = UserLocationSerializer(
            location,
            data=request.data,
            partial=partial
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            "message": "Location updated successfully.",
            "location": serializer.data
        })


# ============================================================
# BLOCK A USER
# POST / DELETE
# ============================================================

class BlockProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, profile_id):

        my_profile = get_my_profile(request.user)

        target = get_object_or_404(
            Profile,
            id=profile_id
        )

        if my_profile.id == target.id:

            return Response(
                {"error": "You cannot block yourself."},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():

            block, created = Block.objects.get_or_create(
                blocker=my_profile,
                blocked=target
            )

            # Deactivate an existing match between the two users.
            first, second = get_ordered_profiles(
                my_profile,
                target
            )

            Match.objects.filter(
                user_one=first,
                user_two=second,
                is_active=True
            ).update(
                is_active=False,
                unmatched_at=timezone.now()
            )

        if not created:

            return Response({
                "message": "This profile is already blocked.",
                "is_blocked": True
            })

        return Response(
            {
                "message": "Profile blocked successfully.",
                "is_blocked": True,
                "block_id": str(block.id)
            },
            status=status.HTTP_201_CREATED
        )

    def delete(self, request, profile_id):

        my_profile = get_my_profile(request.user)

        target = get_object_or_404(
            Profile,
            id=profile_id
        )

        deleted_count, details = Block.objects.filter(
            blocker=my_profile,
            blocked=target
        ).delete()

        if deleted_count == 0:

            return Response(
                {"error": "This profile is not blocked by you."},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response({
            "message": "Profile unblocked successfully.",
            "is_blocked": False
        })


# ============================================================
# REPORT A USER
# POST
# ============================================================

class ReportProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, profile_id):

        my_profile = get_my_profile(request.user)

        target = get_object_or_404(
            Profile,
            id=profile_id
        )

        if my_profile.id == target.id:

            return Response(
                {"error": "You cannot report your own profile."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = ReportSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        report = serializer.save(
            reporter=my_profile,
            reported_profile=target
        )

        return Response(
            {
                "message": "Report submitted successfully.",
                "report": ReportSerializer(report).data
            },
            status=status.HTTP_201_CREATED
        )


# ============================================================
# LIST ACTIVE MATCHES
# GET
# ============================================================

class MatchListView(generics.ListAPIView):

    permission_classes = [IsAuthenticated]

    serializer_class = MatchSerializer

    pagination_class = LimitOffsetPagination

    def get_queryset(self):

        my_profile = get_my_profile(self.request.user)

        return Match.objects.filter(
            Q(user_one=my_profile) |
            Q(user_two=my_profile),
            is_active=True
        ).select_related(
            "user_one",
            "user_two",
            "user_one__user",
            "user_two__user"
        ).prefetch_related(
            "user_one__photos",
            "user_two__photos"
        ).order_by("-matched_at")


# ============================================================
# RETRIEVE NOTIFICATIONS
# GET
# ============================================================

class NotificationListView(generics.ListAPIView):

    permission_classes = [IsAuthenticated]

    serializer_class = NotificationSerializer

    pagination_class = LimitOffsetPagination

    def get_queryset(self):

        my_profile = get_my_profile(self.request.user)

        queryset = Notification.objects.filter(
            recipient=my_profile
        ).select_related(
            "actor",
            "related_match"
        ).prefetch_related(
            "actor__photos"
        )

        # Optional:
        # /notifications/?is_read=false
        is_read = self.request.query_params.get("is_read")

        if is_read is not None:

            if is_read.lower() not in ["true", "false"]:
                return queryset.none()

            queryset = queryset.filter(
                is_read=is_read.lower() == "true"
            )

        return queryset.order_by("-created_at")


