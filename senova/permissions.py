
from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import (
    Block,
    Conversation,
    ConversationParticipant,
    Match,
    Message,
    Profile,
)


def get_user_profile(user):
    """
    Safely return the authenticated user's dating profile.
    """
    if not user or not user.is_authenticated:
        return None

    try:
        return user.profile
    except Profile.DoesNotExist:
        return None


def is_blocked_between(profile_one, profile_two):
    """
    Check whether either user has blocked the other.
    """
    if not profile_one or not profile_two:
        return True

    return Block.objects.filter(
        blocker=profile_one,
        blocked=profile_two,
    ).exists() or Block.objects.filter(
        blocker=profile_two,
        blocked=profile_one,
    ).exists()


def get_conversation_from_object(obj):
    """
    Resolve a Conversation from a Conversation or Message object.
    """
    if isinstance(obj, Conversation):
        return obj

    if isinstance(obj, Message):
        return obj.conversation

    return getattr(obj, "conversation", None)


class IsProfileOwner(BasePermission):
    """
    Only allow users to access or modify their own profile.
    """

    message = "You can only access your own profile."

    def has_object_permission(self, request, view, obj):
        profile = get_user_profile(request.user)

        if profile is None:
            return False

        return getattr(obj, "pk", None) == profile.pk


class IsMatchParticipant(BasePermission):
    """
    Only users involved in a match can access that match.
    """

    message = "You are not a participant in this match."

    def has_object_permission(self, request, view, obj):
        profile = get_user_profile(request.user)

        if profile is None:
            return False

        if not isinstance(obj, Match):
            return False

        if not obj.is_active:
            return False

        is_participant = (
            obj.user_one_id == profile.pk
            or obj.user_two_id == profile.pk
        )

        if not is_participant:
            return False

        other_profile = (
            obj.user_two
            if obj.user_one_id == profile.pk
            else obj.user_one
        )

        return not is_blocked_between(profile, other_profile)


class IsConversationParticipant(BasePermission):
    """
    Only active participants can access a conversation.

    Also prevents access when:
    - The conversation is inactive.
    - Its linked match is inactive.
    - The current user has blocked another participant.
    - Another participant has blocked the current user.
    """

    message = "You are not allowed to access this conversation."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
        )

    def has_object_permission(self, request, view, obj):
        profile = get_user_profile(request.user)

        if profile is None:
            return False

        conversation = get_conversation_from_object(obj)

        if conversation is None or not conversation.is_active:
            return False

        # If this conversation belongs to a match,
        # that match must still be active.
        if conversation.match_id:
            if not conversation.match.is_active:
                return False

        participant_exists = ConversationParticipant.objects.filter(
            conversation=conversation,
            profile=profile,
            is_active=True,
        ).exists()

        if not participant_exists:
            return False

        other_participants = ConversationParticipant.objects.filter(
            conversation=conversation,
            is_active=True,
        ).exclude(
            profile=profile,
        ).select_related("profile")

        for participant in other_participants:
            if is_blocked_between(profile, participant.profile):
                return False

        return True


class IsMessageSender(BasePermission):
    """
    Only the original sender can edit or delete their message.
    """

    message = "Only the message sender can perform this action."

    def has_object_permission(self, request, view, obj):
        profile = get_user_profile(request.user)

        if profile is None or not isinstance(obj, Message):
            return False

        if obj.sender_id != profile.pk:
            return False

        # The sender must still have access to the conversation.
        return IsConversationParticipant().has_object_permission(
            request,
            view,
            obj,
        )


class IsReadOnlyOrConversationParticipant(BasePermission):
    """
    Allow public-safe read methods where appropriate.
    Require conversation participation for write methods.

    Use only on endpoints where unauthenticated/read-only access
    is intentionally supported. For private chat endpoints,
    use IsConversationParticipant directly.
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True

        return bool(
            request.user
            and request.user.is_authenticated
        )
