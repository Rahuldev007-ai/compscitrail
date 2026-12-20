from django.urls import path
from .views import WebAdminOverviewView, WebAdminUsersView

urlpatterns = [
    path("overview/", WebAdminOverviewView.as_view(), name="web-admin-overview"),
    path("users/", WebAdminUsersView.as_view(), name="web-admin-users"),
]
