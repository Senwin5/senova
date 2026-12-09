
import os
import firebase_admin

from firebase_admin import credentials, messaging
from django.conf import settings


def initialize_firebase():
    if not firebase_admin._apps:
        credentials_path = os.path.join(
            settings.BASE_DIR,
            "firebase-service-account.json"
        )

        if not os.path.exists(credentials_path):
            raise FileNotFoundError(
                "Firebase service account file not found."
            )

        cred = credentials.Certificate(credentials_path)

        firebase_admin.initialize_app(cred)


def send_push_notification(
    token,
    title,
    body,
    data=None
):
    try:
        initialize_firebase()

        message = messaging.Message(
            notification=messaging.Notification(
                title=title,
                body=body,
            ),
            data={
                str(key): str(value)
                for key, value in (data or {}).items()
            },
            token=token,
        )

        response = messaging.send(message)

        return {
            "success": True,
            "message_id": response,
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error),
        }
