from .subscription_utils import get_user_subscription
from .models import SubscriptionSetting


def get_admin_default_trial_days():
    try:
        setting = SubscriptionSetting.get_solo()
        return setting.free_trial_days
    except Exception:
        return 30


def subscription_status(request):
    admin_trial_days = get_admin_default_trial_days()

    data = {
        "subscription": None,
        "subscription_has_access": True,
        "subscription_days_remaining": None,
        "subscription_access_end_at": None,
        "subscription_current_plan": "",
        "subscription_nav_text": "",
        "subscription_nav_status": "",
        "subscription_default_trial_days": admin_trial_days,
        "subscription_trial_text": f"{admin_trial_days} days free trial",
    }

    user = getattr(request, "user", None)

    if not user or not user.is_authenticated:
        return data

    if user.is_staff or user.is_superuser:
        data.update({
            "subscription_has_access": True,
            "subscription_nav_text": "Admin",
            "subscription_nav_status": "admin",
            "subscription_default_trial_days": admin_trial_days,
            "subscription_trial_text": f"{admin_trial_days} days free trial",
        })
        return data

    try:
        subscription = get_user_subscription(user)

        has_access = subscription.has_active_access()
        actual_days_remaining = subscription.days_remaining()
        access_end_at = subscription.access_end_at()
        is_lifetime_access = bool(getattr(subscription, "is_lifetime_access", False))

        if is_lifetime_access:
            nav_text = "Lifetime"
            nav_status = "active"

        elif has_access:
            # IMPORTANT:
            # Show this particular user's actual remaining days.
            # If admin applied default to all users, this value will automatically become that default.
            nav_text = f"{actual_days_remaining} days left"
            nav_status = "active"

        else:
            nav_text = "Expired"
            nav_status = "expired"

        data.update({
            "subscription": subscription,
            "subscription_has_access": has_access,
            "subscription_days_remaining": actual_days_remaining,
            "subscription_access_end_at": access_end_at,
            "subscription_current_plan": subscription.get_current_plan_display(),
            "subscription_nav_text": nav_text,
            "subscription_nav_status": nav_status,
            "subscription_default_trial_days": admin_trial_days,
            "subscription_trial_text": f"{admin_trial_days} days free trial",
        })

    except Exception:
        data.update({
            "subscription_has_access": False,
            "subscription_nav_text": "Expired",
            "subscription_nav_status": "expired",
            "subscription_default_trial_days": admin_trial_days,
            "subscription_trial_text": f"{admin_trial_days} days free trial",
        })

    return data


def subscription_nav(request):
    return subscription_status(request)

    