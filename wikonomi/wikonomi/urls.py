"""
URL configuration for wikonomi project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from users import views as user_views
from transport_index.views import robots_txt
from django.contrib.sitemaps.views import sitemap
from .sitemaps import sitemaps
from mcp_server.views import openai_apps_challenge
from promotions import views as promotion_views
from .health import health

urlpatterns = [
    path('healthz/', health, name='health'),
    path('.well-known/openai-apps-challenge', openai_apps_challenge, name='openai_apps_challenge'),
    path('robots.txt', robots_txt, name='robots_txt'),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
    path('admin/', admin.site.urls),
    # Override specific allauth URLs to redirect to custom templates
    path('accounts/login/', user_views.allauth_login_redirect, name='allauth_login_redirect'),
    path('accounts/signup/', user_views.allauth_signup_redirect, name='allauth_signup_redirect'),
    path('accounts/logout/', user_views.allauth_logout_redirect, name='allauth_logout_redirect'),
    path('users/', include('users.urls')),
    path('accounts/', include('allauth.urls')),
    path('categories/', include('categories.urls')),
    path('add/', promotion_views.contribute, name='contribute'),
    path('specials/', include('promotions.urls')),
    path('', include('core.urls')),
    path('analytics/', include('analytics.urls')),
    path('guides/', include('guides.urls')),
    path('api/comments/', include('comments.urls')),
    path('transport/', include('transport_index.urls')),
    path('mcp/oauth/', include('mcp_server.urls')),
    path('cabs/', RedirectView.as_view(pattern_name='transport_index:index', permanent=True)),
]

if settings.WIKONOMI_V3_ENABLED:
    from core import rollout
    urlpatterns.insert(0, path("v3/preference/", rollout.preference, name="v3_preference"))
    urlpatterns.insert(0, path("v3/api/tools/", rollout.tools, name="v3_tools"))
    from core.v3 import shell
    from core import pwa
    from earn.alerts import alerts
    urlpatterns.insert(0, path("v3/api/alerts/", alerts))
    urlpatterns.insert(0, path("v3/sw.js", pwa.worker))
    urlpatterns.insert(0, path("v3/icon-<int:size>.png", pwa.icon))
    urlpatterns.insert(0, path("v3/manifest.webmanifest", pwa.manifest))
    from earn.views import earn, follow
    urlpatterns.insert(0, path("v3/api/earn/", earn, name="v3_earn"))
    urlpatterns.insert(0, path("v3/r/<uuid:token>/", follow, name="earn_link"))
    from core.discovery import discover
    from core.storefront import catalogue, SubmitPrice
    urlpatterns.insert(0, path("v3/api/store/<int:pk>/", catalogue, {"kind": "store"}, name="v3_store"))
    urlpatterns.insert(0, path("v3/api/product/<int:pk>/", catalogue, {"kind": "product"}, name="v3_product"))
    urlpatterns.insert(0, path("v3/api/prices/", SubmitPrice.as_view(), name="v3_submit"))
    urlpatterns.insert(0, path("v3/api/discover/", discover, name="v3_discover"))
    urlpatterns.insert(0, path("v3/", shell, name="v3_shell"))

# Serve local media files during development only.
# R2-backed media is served by the configured remote media URL/domain instead.
if settings.DEBUG and not getattr(settings, 'USE_R2_STORAGE', False):
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
