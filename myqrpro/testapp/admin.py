from django.contrib import admin
from .models import *


@admin.register(QRCode)
class QRCodeAdmin(admin.ModelAdmin):
    list_display = [
        "title",
        "user",
        "qr_type",
        "scans",
        "is_active",
        "created_at",
    ]
    list_filter = ["qr_type", "is_active", "created_at"]
    search_fields = ["title", "user__username", "user__email"]
    readonly_fields = ["slug", "qr_image", "scans", "created_at", "updated_at"]



from django.contrib import admin
from .models import UserLoginActivity


@admin.register(UserLoginActivity)
class UserLoginActivityAdmin(admin.ModelAdmin):
    list_display = (
        "email",
        "username",
        "login_method",
        "ip_address",
        "device_type",
        "browser_name",
        "login_at",
    )
    list_filter = ("login_method", "device_type", "browser_name", "login_at")
    search_fields = ("email", "username", "full_name", "ip_address")
    ordering = ("-login_at",)


from django.contrib import admin
from .models import UserSubscription, SubscriptionPayment


@admin.register(UserSubscription)
class UserSubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "current_plan",
        "trial_started_at",
        "trial_ends_at",
        "paid_until",
        "is_blocked",
    )
    list_filter = ("current_plan", "is_blocked", "trial_ends_at", "paid_until")
    search_fields = ("user__username", "user__email")


@admin.register(SubscriptionPayment)
class SubscriptionPaymentAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "plan",
        "amount",
        "status",
        "razorpay_order_id",
        "razorpay_payment_id",
        "paid_from",
        "paid_until",
        "created_at",
        "paid_at",
    )
    list_filter = ("plan", "status", "created_at", "paid_at")
    search_fields = (
        "user__username",
        "user__email",
        "razorpay_order_id",
        "razorpay_payment_id",
    )


from django.contrib import admin
from django.contrib.admin.sites import AlreadyRegistered

from .models import LandingFontFamily


@admin.register(LandingFontFamily)
class LandingFontFamilyAdmin(admin.ModelAdmin):
    list_display = ("name", "css_family", "is_active", "sort_order", "updated_at")
    list_editable = ("is_active", "sort_order")
    search_fields = ("name", "css_family")
    list_filter = ("is_active",)


# If you already have an admin.py with other models, keep that code and add only
# the LandingFontFamily registration above.
# Add this in testapp/admin.py
# from .models import ContactQuery

@admin.register(ContactQuery)
class ContactQueryAdmin(admin.ModelAdmin):
    list_display = ("name", "mobile_number", "email", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("name", "mobile_number", "email", "reason")
    readonly_fields = ("ip_address", "user_agent", "created_at", "updated_at")
