from django.contrib import admin
from django.urls import path,include
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path("admin/", admin.site.urls),
    path('', include("senova_website.urls")),

    # Account and authentication APIs
    path("api/accounts/", include("accounts.urls")),

    # Dating feature APIs
    path("api/senova/", include("senova.urls")),
]


admin.site.site_header = "Senova Admin "
admin.site.site_title = "Senova"

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    
