from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

admin.site.site_header = "Syvantra Control Panel"
admin.site.site_title = "Syvantra"
admin.site.index_title = "Platform Administration"

urlpatterns = [
    # NOTE: order matters — admin.site.urls registers a catch_all_view under
    # its own prefix that 404s anything it doesn't recognize, so our custom
    # "tools/" views must be matched *before* Django hands the request to
    # the admin site's URLconf.
    path(f"{settings.ADMIN_URL_PREFIX}tools/", include("apps.moderation.urls")),
    path(settings.ADMIN_URL_PREFIX, admin.site.urls),
    path("api/v1/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.clans.urls")),
    path("api/v1/", include("apps.matches.urls")),
    path("api/v1/", include("apps.trust.urls")),
    path("api/v1/", include("apps.cms.urls")),
    path("api/v1/", include("apps.tournaments.urls")),
    path("api/v1/", include("apps.payments.urls")),
    path("api/v1/", include("apps.social.urls")),
    path("api/v1/", include("apps.realtime.urls")),
    path("api/v1/", include("apps.seasons.urls")),
    path("api/v1/", include("apps.skins.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
