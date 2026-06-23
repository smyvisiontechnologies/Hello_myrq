from django.urls import path
from django.contrib.auth import views as auth_views

from . import views
from django.contrib.auth.views import LoginView
from .forms import EmailLoginForm

urlpatterns = [
    path("", views.home, name="home"),

    path("signup/", views.signup_view, name="signup"),
    path(
        "login/",
        LoginView.as_view(
            template_name="registration/login.html",
            authentication_form=EmailLoginForm,
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("logout/", views.logout_view, name="logout_view"),

    path("dashboard/", views.dashboard, name="dashboard"),
    path("admin-dashboard/", views.admin_analytics_dashboard, name="admin_analytics_dashboard"),
    path("qr/create/", views.create_qr, name="create_qr"),
    path("qr/saved/", views.saved_qr_codes, name="saved_qr_codes"),
    path("qr/<int:pk>/edit/", views.edit_qr, name="edit_qr"),
    path("qr/<int:pk>/delete/", views.delete_qr, name="delete_qr"),

    path("q/<uuid:slug>/", views.public_qr_landing, name="public_qr_landing"),
    path("subscription/", views.subscription_plans, name="subscription_plans"),
    path("subscription/create-order/", views.create_subscription_order, name="create_subscription_order"),
    path("subscription/verify-payment/", views.verify_subscription_payment, name="verify_subscription_payment"),
    path(
        "admin-panel/subscriptions/",
        views.admin_subscription_management,
        name="admin_subscription_management"
    ),
    path(
    "qr/live-image-preview/",
    views.qr_live_image_preview,
    name="qr_live_image_preview",
),
]