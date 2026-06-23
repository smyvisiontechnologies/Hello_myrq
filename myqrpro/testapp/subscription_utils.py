from calendar import monthrange
from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.utils import timezone

from .models import *

def get_default_free_trial_days():
    setting = SubscriptionSetting.get_solo()
    return setting.free_trial_days

def get_user_subscription(user):
    now = timezone.now()
    free_trial_days = get_default_free_trial_days()

    if free_trial_days > 0:
        trial_ends_at = now + timedelta(days=free_trial_days)
    else:
        trial_ends_at = now - timedelta(minutes=1)

    subscription, created = UserSubscription.objects.get_or_create(
        user=user,
        defaults={
            "trial_started_at": now,
            "trial_ends_at": trial_ends_at,
            "current_plan": "FREE_TRIAL",
        }
    )

    return subscription


def add_months(dt, months):
    month = dt.month - 1 + months
    year = dt.year + month // 12
    month = month % 12 + 1
    day = min(dt.day, monthrange(year, month)[1])

    return dt.replace(year=year, month=month, day=day)


def extend_subscription(user, plan):
    subscription = get_user_subscription(user)

    now = timezone.now()
    current_end = subscription.access_end_at()

    if current_end and current_end > now:
        start_from = current_end
    else:
        start_from = now

    if plan == "MONTHLY":
        paid_until = add_months(start_from, 1)
        subscription.current_plan = "MONTHLY"
    elif plan == "YEARLY":
        paid_until = add_months(start_from, 12)
        subscription.current_plan = "YEARLY"
    else:
        raise ValueError("Invalid subscription plan")

    subscription.paid_until = paid_until
    subscription.is_blocked = False
    subscription.save()

    return subscription, start_from, paid_until


def subscription_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")

        if not request.user.is_active:
            logout(request)
            messages.error(request, "Your account login is disabled by admin.")
            return redirect("login")

        if request.user.is_staff or request.user.is_superuser:
            return view_func(request, *args, **kwargs)

        subscription = get_user_subscription(request.user)

        if not subscription.has_active_access():
            messages.error(
                request,
                "Your free trial or subscription has expired. Please recharge your plan to continue."
            )
            return redirect("subscription_plans")

        return view_func(request, *args, **kwargs)

    return wrapper
    