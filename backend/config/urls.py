"""
URL configuration for CompSciTrail project.
"""

from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.accounts.views import panel_dashboard_view, panel_profile_view
from apps.curriculum.views import curriculum_page_view
from apps.public_site.views import home_page_view, login_page_view

urlpatterns = [
    path("admin/", admin.site.urls),
    # Public, Curriculum & User Panel Django template pages
    path("", home_page_view, name="home"),
    path("login/", login_page_view, name="login"),
    path("curriculum/", curriculum_page_view, name="curriculum"),
    path("panel/", panel_dashboard_view, name="panel_dashboard"),
    path("panel/profile/", panel_profile_view, name="panel_profile"),
    # JWT Auth & REST API
    path("api/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/public/", include("apps.public_site.urls")),
    path("api/curriculum/", include("apps.curriculum.urls")),
    path("api/accounts/", include("apps.accounts.urls")),
]
