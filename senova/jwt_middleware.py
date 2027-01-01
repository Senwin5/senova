
from channels.db import database_sync_to_async
from rest_framework_simplejwt.authentication import JWTAuthentication


class JWTAuthMiddleware:
    """
    Authenticate WebSocket connections using SimpleJWT.

    Flutter should send:
        Authorization: Bearer ACCESS_TOKEN
    """

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        scope = dict(scope)

        headers = dict(scope.get("headers", []))

        authorization = headers.get(b"authorization", b"").decode(
            "utf-8"
        )

        user = await self.get_user_from_token(authorization)
        print("========== WEBSOCKET JWT DEBUG ==========")
        print("AUTHORIZATION HEADER PRESENT:", bool(authorization))
        print("AUTHORIZATION START:", authorization[:15] if authorization else "MISSING")
        print("USER AUTHENTICATED:", user.is_authenticated)
        print("USER ID:", getattr(user, "id", None))
        print("=========================================")

        scope["user"] = user

        return await self.inner(scope, receive, send)

    @database_sync_to_async
    def get_user_from_token(self, authorization):
        jwt_authentication = JWTAuthentication()

        if not authorization:
            from django.contrib.auth.models import AnonymousUser
            return AnonymousUser()

        try:
            parts = authorization.split()

            if len(parts) != 2:
                from django.contrib.auth.models import AnonymousUser
                return AnonymousUser()

            if parts[0].lower() != "bearer":
                from django.contrib.auth.models import AnonymousUser
                return AnonymousUser()

            raw_token = parts[1]

            validated_token = (
                jwt_authentication.get_validated_token(raw_token)
            )

            return jwt_authentication.get_user(validated_token)

        except Exception:
            from django.contrib.auth.models import AnonymousUser
            return AnonymousUser()

