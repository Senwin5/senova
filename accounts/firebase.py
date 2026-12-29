
import os

import firebase_admin
from firebase_admin import credentials
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def get_firebase_app():
    """
    Initialize Firebase Admin SDK once.
    Reuse the existing app for Google authentication and FCM.
    """

    try:
        return firebase_admin.get_app()
    except ValueError:
        pass

    credential_path = settings.FIREBASE_SERVICE_ACCOUNT_PATH

    if not os.path.isfile(credential_path):
        raise ImproperlyConfigured(
            "Firebase service account file was not found. "
            "Check FIREBASE_SERVICE_ACCOUNT_PATH."
        )

    cred = credentials.Certificate(credential_path)

    return firebase_admin.initialize_app(cred)
