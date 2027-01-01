"""
ASGI config for sen project.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "sen.settings",
)

django_asgi_app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter

from senova.jwt_middleware import JWTAuthMiddleware
from senova.routing import websocket_urlpatterns


application = ProtocolTypeRouter({
    "http": django_asgi_app,

    "websocket": JWTAuthMiddleware(
        URLRouter(websocket_urlpatterns)
    ),
})