
import uuid

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from django.db import models, transaction
from django.utils import timezone

from .models import (
    Block,
    Conversation,
    ConversationParticipant,
    Match,
    Message,
    Profile,
)


MAX_MESSAGE_LENGTH = 5000


class ChatConsumer(AsyncJsonWebsocketConsumer):
    """
    Real-time chat WebSocket consumer.

    Client events:
        {
            "type": "message",
            "content": "Hello",
            "reply_to": "optional-message-uuid"
        }

        {
            "type": "typing",
            "is_typing": true
        }

        {
            "type": "read",
            "last_read_message_id": "optional-message-uuid"
        }

    Server events:
        message
        typing
        read_receipt
        connected
        error
    """

    async def connect(self):
        self.user = self.scope.get("user")
        self.profile = None
        self.conversation = None
        self.conversation_id = None
        self.room_group_name = None

        # Require an authenticated user.
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4401)
            return

        # Get conversation UUID from the WebSocket URL.
        raw_conversation_id = self.scope.get("url_route", {}).get(
            "kwargs", {}
        ).get("conversation_id")

        try:
            self.conversation_id = uuid.UUID(str(raw_conversation_id))
        except (ValueError, TypeError, AttributeError):
            await self.close(code=4404)
            return

        # Verify the user's conversation access.
        access = await self.check_conversation_access(
            self.user.id,
            self.conversation_id,
        )

        if not access:
            print("========== CHAT ACCESS DENIED ==========")
            print("USER ID:", self.user.id)
            print("CONVERSATION ID:", self.conversation_id)
            print("Reason: User is not an active participant, profile missing, or blocked.")
            print("========================================")
            await self.close(code=4403)
            return

        self.profile = access["profile"]
        self.conversation = access["conversation"]

        # Channel group names must be valid and reasonably short.
        self.room_group_name = (
            f"chat_{self.conversation_id.hex}"
        )

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name,
        )

        await self.accept()

        await self.send_json({
            "type": "connected",
            "message": "Connected to conversation.",
            "conversation_id": str(self.conversation_id),
            "profile_id": str(self.profile.id),
        })

    async def disconnect(self, close_code):
        """
        Remove this connection from the conversation group.
        """

        if self.room_group_name:
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name,
            )

    async def receive_json(self, content, **kwargs):
        """
        Receive JSON events from the Flutter application.
        """

        if not isinstance(content, dict):
            await self.send_error("Invalid message format.")
            return

        event_type = content.get("type")

        if event_type == "message":
            await self.handle_message(content)

        elif event_type == "typing":
            await self.handle_typing(content)

        elif event_type == "read":
            await self.handle_read_receipt(content)

        else:
            await self.send_error("Unsupported event type.")

    # ---------------------------------------------------------
    # MESSAGE HANDLING
    # ---------------------------------------------------------

    async def handle_message(self, data):
        """
        Create a text message and broadcast it to the conversation.
        """

        content = data.get("content", "")

        if not isinstance(content, str):
            await self.send_error("Message content must be text.")
            return

        content = content.strip()

        if not content:
            await self.send_error("Message cannot be empty.")
            return

        if len(content) > MAX_MESSAGE_LENGTH:
            await self.send_error(
                f"Message cannot exceed {MAX_MESSAGE_LENGTH} characters."
            )
            return

        reply_to_id = data.get("reply_to")

        if reply_to_id:
            try:
                reply_to_id = uuid.UUID(str(reply_to_id))
            except (ValueError, TypeError):
                await self.send_error("Invalid reply message ID.")
                return

        message_data = await self.create_chat_message(
            user_id=self.user.id,
            conversation_id=self.conversation_id,
            content=content,
            reply_to_id=reply_to_id,
        )

        if not message_data:
            await self.send_error(
                "Unable to send message. Conversation access may have changed."
            )
            return

        # Broadcast the saved message to every connected participant.
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat.message",
                "message": message_data,
            },
        )

    async def chat_message(self, event):
        """
        Deliver a new message to this WebSocket connection.
        """

        await self.send_json({
            "type": "message",
            "data": event["message"],
        })

    # ---------------------------------------------------------
    # TYPING INDICATORS
    # ---------------------------------------------------------

    async def handle_typing(self, data):
        """
        Broadcast typing status without saving it to the database.
        """

        is_typing = data.get("is_typing", False)

        if not isinstance(is_typing, bool):
            await self.send_error("is_typing must be true or false.")
            return

        # Do not broadcast typing events if access has been revoked.
        allowed = await self.check_conversation_access(
            self.user.id,
            self.conversation_id,
        )

        if not allowed:
            await self.close(code=4403)
            return

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat.typing",
                "profile_id": str(self.profile.id),
                "display_name": self.profile.display_name,
                "is_typing": is_typing,
            },
        )

    async def chat_typing(self, event):
        """
        Deliver typing status to connected participants.
        """

        # Do not send the typing event back to its sender.
        if event["profile_id"] == str(self.profile.id):
            return

        await self.send_json({
            "type": "typing",
            "profile_id": event["profile_id"],
            "display_name": event["display_name"],
            "is_typing": event["is_typing"],
        })

    # ---------------------------------------------------------
    # READ RECEIPTS
    # ---------------------------------------------------------

    async def handle_read_receipt(self, data):
        """
        Update the participant's last_read_at timestamp.

        Your current model stores read status at the participant
        level, not separately for every message.
        """

        last_read_message_id = data.get("last_read_message_id")

        if last_read_message_id:
            try:
                last_read_message_id = uuid.UUID(
                    str(last_read_message_id)
                )
            except (ValueError, TypeError):
                await self.send_error("Invalid message ID.")
                return

        receipt_data = await self.update_read_receipt(
            user_id=self.user.id,
            conversation_id=self.conversation_id,
            last_read_message_id=last_read_message_id,
        )

        if not receipt_data:
            await self.send_error("Unable to update read receipt.")
            return

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat.read",
                "profile_id": receipt_data["profile_id"],
                "display_name": receipt_data["display_name"],
                "last_read_at": receipt_data["last_read_at"],
                "last_read_message_id": receipt_data[
                    "last_read_message_id"
                ],
            },
        )

    async def chat_read(self, event):
        """
        Deliver read receipt to the other participants.
        """

        if event["profile_id"] == str(self.profile.id):
            return

        await self.send_json({
            "type": "read_receipt",
            "profile_id": event["profile_id"],
            "display_name": event["display_name"],
            "last_read_at": event["last_read_at"],
            "last_read_message_id": event["last_read_message_id"],
        })

    # ---------------------------------------------------------
    # ERROR RESPONSE
    # ---------------------------------------------------------

    async def send_error(self, message):
        await self.send_json({
            "type": "error",
            "message": message,
        })

    # ---------------------------------------------------------
    # DATABASE OPERATIONS
    # ---------------------------------------------------------

    @database_sync_to_async
    def check_conversation_access(self, user_id, conversation_id):
        """
        Check:
        1. User has a profile.
        2. Conversation exists and is active.
        3. User is an active participant.
        4. Linked match is still active.
        5. Participants belong to the linked match.
        6. No participant is blocked by another participant.
        """

        try:
            profile = Profile.objects.get(user_id=user_id)

            conversation = (
                Conversation.objects
                .select_related("match")
                .get(
                    id=conversation_id,
                    is_active=True,
                )
            )

        except (
            Profile.DoesNotExist,
            Conversation.DoesNotExist,
        ):
            return None

        participants = list(
            ConversationParticipant.objects.filter(
                conversation=conversation,
                is_active=True,
            ).select_related("profile")
        )

        participant_profiles = [
            participant.profile for participant in participants
        ]

        # The current user must be an active participant.
        is_participant = any(
            participant.profile_id == profile.id
            for participant in participants
        )

        if not is_participant:
            return None

        # A conversation linked to a match requires an active match.
        if conversation.match_id:
            match = conversation.match

            if not match or not match.is_active:
                return None

            match_profile_ids = {
                match.user_one_id,
                match.user_two_id,
            }

            conversation_profile_ids = {
                participant.profile_id
                for participant in participants
            }

            # Prevent unrelated profiles from being added to a
            # match conversation.
            if not conversation_profile_ids.issubset(
                match_profile_ids
            ):
                return None

        # Reject access if any other active participant is blocked
        # by the current profile, or has blocked the current profile.
        other_profile_ids = [
            other.id
            for other in participant_profiles
            if other.id != profile.id
        ]

        if other_profile_ids:
            blocked = Block.objects.filter(
                models.Q(
                    blocker=profile,
                    blocked_id__in=other_profile_ids,
                )
                | models.Q(
                    blocked=profile,
                    blocker_id__in=other_profile_ids,
                )
            ).exists()

            if blocked:
                return None

        return {
            "profile": profile,
            "conversation": conversation,
        }

    @database_sync_to_async
    def create_chat_message(
        self,
        user_id,
        conversation_id,
        content,
        reply_to_id=None,
    ):
        """
        Create a message safely inside a database transaction.

        Access is checked again before saving, so a user whose
        access was revoked cannot keep sending messages through
        an already-open WebSocket.
        """

        with transaction.atomic():

            try:
                profile = Profile.objects.get(user_id=user_id)

                conversation = (
                    Conversation.objects
                    .select_for_update()
                    .select_related("match")
                    .get(
                        id=conversation_id,
                        is_active=True,
                    )
                )

                participant = (
                    ConversationParticipant.objects
                    .select_for_update()
                    .get(
                        conversation=conversation,
                        profile=profile,
                        is_active=True,
                    )
                )

            except (
                Profile.DoesNotExist,
                Conversation.DoesNotExist,
                ConversationParticipant.DoesNotExist,
            ):
                return None

            # Recheck match status.
            if conversation.match_id:
                if not conversation.match.is_active:
                    return None

            # Recheck blocking between participants.
            other_participant_ids = list(
                ConversationParticipant.objects.filter(
                    conversation=conversation,
                    is_active=True,
                )
                .exclude(profile=profile)
                .values_list("profile_id", flat=True)
            )

            if other_participant_ids:
                blocked = Block.objects.filter(
                    models.Q(
                        blocker=profile,
                        blocked_id__in=other_participant_ids,
                    )
                    | models.Q(
                        blocked=profile,
                        blocker_id__in=other_participant_ids,
                    )
                ).exists()

                if blocked:
                    return None

            # Validate reply message.
            reply_to = None

            if reply_to_id:
                reply_to = Message.objects.filter(
                    id=reply_to_id,
                    conversation=conversation,
                ).first()

                if not reply_to:
                    return None

            message = Message.objects.create(
                conversation=conversation,
                sender=profile,
                message_type=Message.MessageType.TEXT,
                content=content,
                reply_to=reply_to,
            )

            conversation.updated_at = timezone.now()
            conversation.save(update_fields=["updated_at"])

            return {
                "id": str(message.id),
                "conversation_id": str(conversation.id),
                "sender_id": str(profile.id),
                "sender_name": profile.display_name,
                "message_type": message.message_type,
                "content": message.content,
                "reply_to": (
                    str(reply_to.id) if reply_to else None
                ),
                "is_edited": message.is_edited,
                "is_deleted": message.is_deleted,
                "sent_at": message.sent_at.isoformat(),
            }

    @database_sync_to_async
    def update_read_receipt(
        self,
        user_id,
        conversation_id,
        last_read_message_id=None,
    ):
        """
        Update ConversationParticipant.last_read_at.
        """

        try:
            profile = Profile.objects.get(user_id=user_id)

            conversation = Conversation.objects.get(
                id=conversation_id,
                is_active=True,
            )

            participant = ConversationParticipant.objects.get(
                conversation=conversation,
                profile=profile,
                is_active=True,
            )

        except (
            Profile.DoesNotExist,
            Conversation.DoesNotExist,
            ConversationParticipant.DoesNotExist,
        ):
            return None

        # If a message ID was supplied, it must belong to this
        # conversation and must not be a message from the future.
        if last_read_message_id:
            message = Message.objects.filter(
                id=last_read_message_id,
                conversation=conversation,
            ).first()

            if not message:
                return None

            participant.last_read_at = message.sent_at

        else:
            participant.last_read_at = timezone.now()

        participant.save(update_fields=["last_read_at"])

        return {
            "profile_id": str(profile.id),
            "display_name": profile.display_name,
            "last_read_at": participant.last_read_at.isoformat(),
            "last_read_message_id": (
                str(last_read_message_id)
                if last_read_message_id
                else None
            ),
        }
