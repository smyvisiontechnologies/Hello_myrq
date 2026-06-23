from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from .models import UserLoginActivity


def get_client_ip(request):
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")

    if forwarded_for:
        return forwarded_for.split(",")[0].strip()

    return request.META.get("REMOTE_ADDR")


def get_browser_name(user_agent):
    ua = (user_agent or "").lower()

    if "edg" in ua:
        return "Microsoft Edge"
    if "chrome" in ua and "safari" in ua:
        return "Google Chrome"
    if "firefox" in ua:
        return "Mozilla Firefox"
    if "safari" in ua and "chrome" not in ua:
        return "Safari"
    if "opera" in ua or "opr" in ua:
        return "Opera"

    return "Unknown Browser"


def get_device_type(user_agent):
    ua = (user_agent or "").lower()

    if "ipad" in ua or "tablet" in ua:
        return "TABLET"
    if "mobile" in ua or "android" in ua or "iphone" in ua:
        return "MOBILE"
    if "windows" in ua or "macintosh" in ua or "linux" in ua:
        return "DESKTOP"

    return "UNKNOWN"


def get_login_method(request, user):
    path = request.path.lower()

    if "/accounts/google/" in path:
        return "GOOGLE"

    if "/login" in path:
        return "EMAIL"

    try:
        if user.socialaccount_set.filter(provider="google").exists():
            return "GOOGLE"
    except Exception:
        pass

    return "EMAIL"


@receiver(user_logged_in, dispatch_uid="save_user_login_activity")
def save_user_login_activity(sender, request, user, **kwargs):
    user_agent = request.META.get("HTTP_USER_AGENT", "")

    UserLoginActivity.objects.create(
        user=user,
        username=user.username or "",
        email=user.email or "",
        full_name=user.get_full_name() or "",
        login_method=get_login_method(request, user),
        ip_address=get_client_ip(request),
        user_agent=user_agent,
        browser_name=get_browser_name(user_agent),
        device_type=get_device_type(user_agent),
        login_path=request.path,
    )



from datetime import timedelta
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import UserSubscription


@receiver(post_save, sender=User, dispatch_uid="create_user_free_trial_subscription")
def create_user_free_trial_subscription(sender, instance, created, **kwargs):
    if created:
        joined_at = instance.date_joined or timezone.now()

        UserSubscription.objects.get_or_create(
            user=instance,
            defaults={
                "trial_started_at": joined_at,
                "trial_ends_at": joined_at + timedelta(days=30),
                "current_plan": "FREE_TRIAL",
            }
        )