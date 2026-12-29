
from firebase_admin import auth

from .firebase import get_firebase_app


def verify_google_id_token(id_token):
    """
    Verify a Firebase ID token issued after Google sign-in.

    Returns verified Firebase claims.
    """

    if not id_token:
        raise ValueError("Firebase ID token is required.")

    decoded_token = auth.verify_id_token(
        id_token,
        app=get_firebase_app(),
        check_revoked=True,
    )

    # Only accept Google-authenticated Firebase sessions.
    firebase_claims = decoded_token.get("firebase", {})

    if firebase_claims.get("sign_in_provider") != "google.com":
        raise ValueError("Please sign in using Google.")

    if not decoded_token.get("email_verified", False):
        raise ValueError("Your Google email must be verified.")

    if not decoded_token.get("email"):
        raise ValueError("Firebase token does not contain an email.")

    return decoded_token
