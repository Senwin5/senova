
from django.urls import path

from .views import (
    MyProfileView,
    DatingPreferenceView,
    ProfileDiscoveryView,
    ProfilePhotoUploadView,
    InterestListView,
    UpdateUserInterestsView,
    LikeProfileView,
)


urlpatterns = [

    # Current user's profile
    path(
        "profile/me/",
        MyProfileView.as_view(),
        name="my-profile"
    ),

    # Dating preferences
    path(
        "preferences/",
        DatingPreferenceView.as_view(),
        name="dating-preferences"
    ),

    # Vertical discovery feed
    path(
        "discover/",
        ProfileDiscoveryView.as_view(),
        name="profile-discovery"
    ),

    # Upload profile photos
    path(
        "profile/photos/",
        ProfilePhotoUploadView.as_view(),
        name="upload-profile-photo"
    ),

    # Available interests
    path(
        "interests/",
        InterestListView.as_view(),
        name="interest-list"
    ),

    # Select interests
    path(
        "interests/my/",
        UpdateUserInterestsView.as_view(),
        name="my-interests"
    ),

    # Like another user
    path(
        "profiles/<uuid:profile_id>/like/",
        LikeProfileView.as_view(),
        name="like-profile"
    ),

]
