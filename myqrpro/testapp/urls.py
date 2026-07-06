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
 path("contact/", views.contact_page, name="contact_page"),

    path(
        "admin-queries/",
        views.admin_queries,
        name="admin_queries"
    ),

    path(
        "admin-query/<int:pk>/",
        views.admin_query_detail,
        name="admin_query_detail"
    ),

    path(
        "export-contact-queries/",
        views.export_contact_queries_excel,
        name="export_contact_queries_excel"
    ),
    path(
    "admin-user/<int:user_id>/",
    views.admin_user_detail,
    name="admin_user_detail"
),
path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="testapp/password_reset.html",
            email_template_name="testapp/password_reset_email.html",
            subject_template_name="testapp/password_reset_subject.txt",
            success_url="/password-reset/done/",
        ),
        name="password_reset",
    ),

    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="testapp/password_reset_done.html"
        ),
        name="password_reset_done",
    ),

    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="testapp/password_reset_confirm.html",
            success_url="/reset/done/",
        ),
        name="password_reset_confirm",
    ),

    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="testapp/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),
    # ================= FEEDBACK QR URLS - ADD TO testapp/urls.py urlpatterns =================

path("feedback/<uuid:slug>/", views.submit_feedback_response, name="submit_feedback_response"),
path("feedback-responses/<int:qr_id>/", views.feedback_responses, name="feedback_responses"),
path("feedback-response/<int:response_id>/", views.feedback_response_detail, name="feedback_response_detail"),
path("feedback-responses/<int:qr_id>/export/", views.export_feedback_responses_excel, name="export_feedback_responses_excel"),

]