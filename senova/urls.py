
from django.urls import path

from .views import (
    BlueprintCompatibilityView,
    BlueprintQuestionListView,
    ChatListView,
   
    ConnectionBlueprintView,
    ConversationMessagesView,
    DirectConversationView,
    MyProfileView,
    DatingPreferenceView,
    OpenConversationView,
    ProfileDiscoveryView,
    ProfilePhotoUploadView,
    InterestListView,
    UpdateUserInterestsView,
    LikeProfileView,
    UserLocationView,
    BlockProfileView,
    ReportProfileView,
    MatchListView,
    NotificationListView,
)


urlpatterns = [

    # ========================================================
    # PROFILE
    # ========================================================

    path(
        "profile/me/",
        MyProfileView.as_view(),
        name="my-profile"
    ),

    # ========================================================
    # DATING PREFERENCES
    # ========================================================

    path(
        "preferences/",
        DatingPreferenceView.as_view(),
        name="dating-preferences"
    ),

    # ========================================================
    # VERTICAL SCROLL DISCOVERY
    # ========================================================

    path(
        "discover/",
        ProfileDiscoveryView.as_view(),
        name="profile-discovery"
    ),

    # ========================================================
    # PROFILE PHOTOS
    # ========================================================

    path(
        "profile/photos/",
        ProfilePhotoUploadView.as_view(),
        name="upload-profile-photo"
    ),

    # ========================================================
    # INTERESTS
    # ========================================================

    path(
        "interests/",
        InterestListView.as_view(),
        name="interest-list"
    ),

    path(
        "interests/my/",
        UpdateUserInterestsView.as_view(),
        name="my-interests"
    ),

    # ========================================================
    # LIKE PROFILE
    # ========================================================

    path(
        "profiles/<uuid:profile_id>/like/",
        LikeProfileView.as_view(),
        name="like-profile"
    ),

    # ========================================================
    # USER LOCATION
    # ========================================================

    path(
        "location/",
        UserLocationView.as_view(),
        name="user-location"
    ),

    # ========================================================
    # BLOCK / UNBLOCK PROFILE
    # ========================================================

    path(
        "profiles/<uuid:profile_id>/block/",
        BlockProfileView.as_view(),
        name="block-profile"
    ),

    # ========================================================
    # REPORT PROFILE
    # ========================================================

    path(
        "profiles/<uuid:profile_id>/report/",
        ReportProfileView.as_view(),
        name="report-profile"
    ),

    # ========================================================
    # MATCHES
    # ========================================================

    path(
        "matches/",
        MatchListView.as_view(),
        name="match-list"
    ),

    # ========================================================
    # NOTIFICATIONS
    # ========================================================

    path(
        "notifications/",
        NotificationListView.as_view(),
        name="notification-list"
    ),


    path(
        "blueprint/questions/",
        BlueprintQuestionListView.as_view(),
        name="blueprint-questions"
    ),

    path(
        "blueprint/me/",
        ConnectionBlueprintView.as_view(),
        name="blueprint-me"
    ),

    path(
        "blueprint/compatibility/<uuid:profile_id>/",
        BlueprintCompatibilityView.as_view(),
        name="blueprint-compatibility"
    ),

    # CHAT APIs

    path(
        "chats/",
        ChatListView.as_view(),
        name="chat-list"
    ),

    path(
        "chats/open/<uuid:match_id>/",
        OpenConversationView.as_view(),
        name="open-conversation"
    ),

    path(
        "chats/direct/<uuid:profile_id>/",
        DirectConversationView.as_view(),
        name="direct-conversation"
    ),

    path(
        "chats/<uuid:conversation_id>/messages/",
        ConversationMessagesView.as_view(),
        name="conversation-messages"
    ),


]
