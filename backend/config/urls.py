"""
URL configuration for CompSciTrail project.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.accounts.views import (
    CheckEmailView,
    CheckUsernameView,
    IdentifierTokenObtainPairView,
    OTPConfirmView,
    OTPRequestView,
    OTPVerifyView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RegisterView,
    forgot_password_page_view,
    panel_dashboard_view,
    panel_profile_view,
    register_page_view,
    reset_password_page_view,
    verify_email_page_view,
    welcome_page_view,
)
from apps.curriculum.views import curriculum_page_view
from apps.pages.views import (
    about_view,
    announcements_view,
    contact_view,
    faq_view,
    guide_detail_view,
    guides_list_view,
    plans_view,
    privacy_view,
    resources_view,
    roadmap_view,
    robots_txt_view,
    search_view,
    sitemap_xml_view,
    terms_view,
)
from apps.public_site.views import home_page_view, login_page_view
from apps.web_admin.views import (
    web_admin_activity_view,
    web_admin_analytics_view,
    web_admin_content_view,
    web_admin_curriculum_view,
    web_admin_dashboard_view,
    web_admin_messages_view,
    web_admin_settings_view,
    web_admin_users_view,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    # Public, Curriculum, User Panel & Web Admin Django template pages
    path("", home_page_view, name="home"),
    path("login/", login_page_view, name="login"),
    path("register/", register_page_view, name="register"),
    path("forgot-password/", forgot_password_page_view, name="forgot_password"),
    path("reset-password/<str:uidb64>/<str:token>/", reset_password_page_view, name="reset_password"),
    path("welcome/", welcome_page_view, name="welcome"),
    path("verify-email/<str:token>/", verify_email_page_view, name="verify_email"),
    path("curriculum/", curriculum_page_view, name="curriculum"),
    path("panel/", panel_dashboard_view, name="panel_dashboard"),
    path("panel/profile/", panel_profile_view, name="panel_profile"),
    path("web-admin/", web_admin_dashboard_view, name="web_admin_dashboard"),
    path("web-admin/analytics/", web_admin_analytics_view, name="web_admin_analytics"),
    path("web-admin/users/", web_admin_users_view, name="web_admin_users"),
    path("web-admin/curriculum/", web_admin_curriculum_view, name="web_admin_curriculum"),
    path("web-admin/content/", web_admin_content_view, name="web_admin_content"),
    path("web-admin/messages/", web_admin_messages_view, name="web_admin_messages"),
    path("web-admin/settings/", web_admin_settings_view, name="web_admin_settings"),
    path("web-admin/activity/", web_admin_activity_view, name="web_admin_activity"),
    # Pages app routes
    path("about/", about_view, name="about"),
    path("contact/", contact_view, name="contact"),
    path("guides/", guides_list_view, name="guides_list"),
    path("guides/<slug:slug>/", guide_detail_view, name="guide_detail"),
    path("resources/", resources_view, name="resources"),
    path("roadmap/", roadmap_view, name="roadmap"),
    path("faq/", faq_view, name="faq"),
    path("plans/", plans_view, name="plans"),
    path("announcements/", announcements_view, name="announcements"),
    path("privacy/", privacy_view, name="privacy"),
    path("terms/", terms_view, name="terms"),
    path("search/", search_view, name="search"),
    # SEO
    path("sitemap.xml", sitemap_xml_view, name="sitemap_xml"),
    path("robots.txt", robots_txt_view, name="robots_txt"),
    # JWT Auth & REST API
    path("api/auth/token/", IdentifierTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/auth/register/", RegisterView.as_view(), name="api-register"),
    path("api/auth/check-username/", CheckUsernameView.as_view(), name="api-check-username"),
    path("api/auth/check-email/", CheckEmailView.as_view(), name="api-check-email"),
    path("api/auth/password-reset/request/", OTPRequestView.as_view(), name="api-otp-request"),
    path("api/auth/password-reset/resend/", OTPRequestView.as_view(), name="api-otp-resend"),
    path("api/auth/password-reset/verify/", OTPVerifyView.as_view(), name="api-otp-verify"),
    path("api/auth/password-reset/confirm/", OTPConfirmView.as_view(), name="api-otp-confirm"),
    path("api/auth/password-reset/", PasswordResetRequestView.as_view(), name="api-password-reset"),
    path("api/public/", include("apps.public_site.urls")),
    path("api/curriculum/", include("apps.curriculum.urls")),
    path("api/accounts/", include("apps.accounts.urls")),
    path("api/web-admin/", include("apps.web_admin.urls")),
    path("api/pages/", include("apps.pages.urls")),
]

handler404 = "apps.pages.views.custom_404_view"
handler500 = "apps.pages.views.custom_500_view"

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
