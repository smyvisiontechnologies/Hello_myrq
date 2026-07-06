from datetime import datetime, timedelta, time
import base64
import uuid

import razorpay

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.db.models import F, Sum, Count, Q
from django.http import JsonResponse
from django.db.models.functions import (
    TruncMinute,
    TruncHour,
    TruncDay,
    TruncMonth,
    ExtractHour,
    TruncDate,
)
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .forms import *
from .models import *
from .subscription_utils import (
    get_user_subscription,
    extend_subscription,
    subscription_required,
)


def get_landing_font_families_for_template():
    default_fonts = [
        {"name": "Inter", "css_family": "Inter", "google_import_url": "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap"},
        {"name": "Poppins", "css_family": "Poppins", "google_import_url": "https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800;900&display=swap"},
        {"name": "Playfair Display", "css_family": "Playfair Display", "google_import_url": "https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700;800;900&display=swap"},
        {"name": "Georgia", "css_family": "Georgia", "google_import_url": ""},
        {"name": "Arial", "css_family": "Arial", "google_import_url": ""},
        {"name": "Times New Roman", "css_family": "Times New Roman", "google_import_url": ""},
    ]

    try:
        admin_fonts = [
            {
                "name": font.name,
                "css_family": font.css_family,
                "google_import_url": font.google_import_url,
            }
            for font in LandingFontFamily.objects.filter(is_active=True).order_by("sort_order", "name")
        ]
    except Exception:
        admin_fonts = []

    seen = set()
    fonts = []

    for font in default_fonts + admin_fonts:
        css_family = font.get("css_family") or font.get("name")
        if css_family and css_family not in seen:
            seen.add(css_family)
            fonts.append(font)

    return fonts


def home(request):
    return render(request, "testapp/home.html")


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = SignUpForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created successfully.")
            return redirect("dashboard")
    else:
        form = SignUpForm()

    return render(request, "testapp/signup.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("home")

def get_current_public_url(request, qr):
    path = reverse(
        "public_qr_landing",
        kwargs={"slug": qr.slug}
    )

    return f"{settings.SITE_URL}{path}"

def refresh_qr_image_with_current_domain(request, qr):
    public_url = get_current_public_url(request, qr)
    qr.generate_qr_image(public_url)


def refresh_user_qr_images_for_current_domain(request):
    qr_codes = QRCode.objects.filter(user=request.user)

    for qr in qr_codes:
        refresh_qr_image_with_current_domain(request, qr)


@require_POST
@login_required
@subscription_required
def qr_live_image_preview(request):
    temp_qr = None

    try:
        current_qr_id = request.POST.get("current_qr_id")

        if current_qr_id:
            existing_qr = QRCode.objects.filter(
                id=current_qr_id,
                user=request.user,
            ).first()

            if existing_qr:
                target_url = get_current_public_url(request, existing_qr)
            else:
                target_url = request.build_absolute_uri("/q/preview/")
        else:
            target_url = request.build_absolute_uri("/q/preview/")

        temp_qr = QRCode.objects.create(
            user=request.user,
            title=request.POST.get("title") or "QR Preview",
            qr_type=request.POST.get("qr_type") or "TEXT",
            data={},
            qr_foreground_color=request.POST.get("qr_foreground_color") or "#111827",
            qr_background_color=request.POST.get("qr_background_color") or "#ffffff",
            qr_style=request.POST.get("qr_style") or "SQUARE",
            qr_frame_style=request.POST.get("qr_frame_style") or "SCAN_BOX",
            qr_frame_text=request.POST.get("qr_frame_text") or "Scan me!",
            qr_frame_color=request.POST.get("qr_frame_color") or "#000000",
            qr_frame_text_color=request.POST.get("qr_frame_text_color") or "#FFFFFF",
            qr_frame_background_color=request.POST.get("qr_frame_background_color") or "#FFFFFF",
            qr_shape_style=request.POST.get("qr_shape_style") or "SQUARE",
            qr_eye_border_color=request.POST.get("qr_eye_border_color") or "#000000",
            qr_eye_center_color=request.POST.get("qr_eye_center_color") or "#000000",
            qr_logo_type=request.POST.get("qr_logo_type") or "NONE",
        )

        if request.FILES.get("qr_logo_upload"):
            temp_qr.qr_logo_upload = request.FILES["qr_logo_upload"]
            temp_qr.save(update_fields=["qr_logo_upload"])

        temp_qr.generate_qr_image(target_url)

        temp_qr.qr_image.open("rb")
        image_bytes = temp_qr.qr_image.read()
        temp_qr.qr_image.close()

        encoded_image = base64.b64encode(image_bytes).decode("utf-8")

        return JsonResponse({
            "success": True,
            "image": f"data:image/png;base64,{encoded_image}",
        })

    except Exception as error:
        return JsonResponse({
            "success": False,
            "error": str(error),
        }, status=400)

    finally:
        if temp_qr:
            if temp_qr.qr_image:
                temp_qr.qr_image.delete(save=False)

            if temp_qr.qr_logo_upload:
                temp_qr.qr_logo_upload.delete(save=False)

            temp_qr.delete()


@login_required
def dashboard(request):
    user_qrs = QRCode.objects.filter(user=request.user)

    total_qrs = user_qrs.count()
    active_qrs = user_qrs.filter(is_active=True).count()
    inactive_qrs = user_qrs.filter(is_active=False).count()
    total_scans = user_qrs.aggregate(total=Sum("scans"))["total"] or 0

    avg_scans = round(total_scans / total_qrs, 1) if total_qrs else 0
    active_percent = int((active_qrs / total_qrs) * 100) if total_qrs else 0

    today_start = timezone.now().replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )

    scans_today = QRScan.objects.filter(
        qr__user=request.user,
        scanned_at__gte=today_start,
    ).count()

    last_24h_scans = QRScan.objects.filter(
        qr__user=request.user,
        scanned_at__gte=timezone.now() - timedelta(hours=24),
    ).count()

    qr_type_display = dict(QRCode.QR_TYPE_CHOICES)

    qr_type_rows = (
        user_qrs
        .values("qr_type")
        .annotate(
            total=Count("id"),
            scans=Sum("scans"),
        )
        .order_by("-total")
    )

    qr_type_stats = []
    type_chart_labels = []
    type_chart_data = []

    for row in qr_type_rows:
        label = qr_type_display.get(row["qr_type"], row["qr_type"])
        total = row["total"] or 0

        qr_type_stats.append({
            "label": label,
            "total": total,
            "scans": row["scans"] or 0,
        })

        type_chart_labels.append(label)
        type_chart_data.append(total)

    top_qrs = user_qrs.order_by("-scans")[:5]

    top_qr_labels = []
    top_qr_scan_data = []

    for qr in top_qrs:
        top_qr_labels.append(qr.title)
        top_qr_scan_data.append(qr.scans or 0)

    now = timezone.now()
    start_day = (now - timedelta(days=6)).replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )

    scan_rows = (
        QRScan.objects
        .filter(qr__user=request.user, scanned_at__gte=start_day)
        .annotate(day=TruncDay("scanned_at"))
        .values("day")
        .annotate(total=Count("id"))
        .order_by("day")
    )

    scan_map = {
        row["day"].date(): row["total"]
        for row in scan_rows
    }

    scan_trend_labels = []
    scan_trend_data = []

    for i in range(7):
        current_day = (start_day + timedelta(days=i)).date()
        scan_trend_labels.append(current_day.strftime("%d %b"))
        scan_trend_data.append(scan_map.get(current_day, 0))

    recent_qrs = user_qrs.order_by("-id")[:6]

    return render(
        request,
        "testapp/dashboard.html",
        {
            "total_qrs": total_qrs,
            "active_qrs": active_qrs,
            "inactive_qrs": inactive_qrs,
            "total_scans": total_scans,
            "avg_scans": avg_scans,
            "active_percent": active_percent,
            "scans_today": scans_today,
            "last_24h_scans": last_24h_scans,
            "qr_type_stats": qr_type_stats,
            "top_qrs": top_qrs,
            "recent_qrs": recent_qrs,
            "scan_trend_labels": scan_trend_labels,
            "scan_trend_data": scan_trend_data,
            "type_chart_labels": type_chart_labels,
            "type_chart_data": type_chart_data,
            "top_qr_labels": top_qr_labels,
            "top_qr_scan_data": top_qr_scan_data,
        },
    )


@login_required
@subscription_required
def saved_qr_codes(request):
    qr_codes = QRCode.objects.filter(user=request.user)

    for qr in qr_codes:
        if not qr.qr_image:
            try:
                refresh_qr_image_with_current_domain(request, qr)
            except Exception as e:
                print("QR refresh failed:", qr.id, e)

    return render(
        request,
        "testapp/saved_qr_codes.html",
        {
            "qr_codes": qr_codes,
        },
    )


def build_payload(form, request):
    c = form.cleaned_data
    qr_type = c["qr_type"]

    if qr_type == "WEBSITE":
        return {
            "website_url": c.get("website_url", ""),
        }

    if qr_type == "TEXT":
        return {
            "text_content": c.get("text_content", ""),
        }

    if qr_type == "IMAGE":
        return {
            "note": "Image QR landing page",
        }

    if qr_type == "LINKS":
        titles = request.POST.getlist("link_titles")
        urls = request.POST.getlist("link_urls")

        links = []

        for title, url in zip(titles, urls):
            if url.strip():
                links.append({
                    "title": title.strip() or url.strip(),
                    "url": url.strip(),
                })

        return {
            "links": links,
        }

    if qr_type == "PRODUCT":
        return {
            "product_name": c.get("product_name", ""),
            "product_brand": c.get("product_brand", ""),
            "product_price": c.get("product_price", ""),
            "product_description": c.get("product_description", ""),
            "product_button_text": c.get("product_button_text", "Contact / Buy Now"),
            "product_button_link": c.get("product_button_link", ""),
        }



    if qr_type == "COUPON":
        valid_until = c.get("coupon_valid_until")
        return {
            "coupon_product_name": c.get("coupon_product_name", ""),
            "coupon_description": c.get("coupon_description", ""),
            "coupon_code": c.get("coupon_code", "SALE25OFF"),
            "coupon_valid_until": valid_until.strftime("%Y-%m-%d") if valid_until else "",
            "coupon_button_text": c.get("coupon_button_text", "Get Coupon"),
            "coupon_redeem_text": c.get("coupon_redeem_text", "Redeem Now"),
            "coupon_redeem_link": c.get("coupon_redeem_link", ""),
            "coupon_display_style": c.get("coupon_display_style", "FLIP"),
        }

    if qr_type == "FEEDBACK":
        return {
            "feedback_title": c.get("feedback_title", "We value your feedback"),
            "feedback_description": c.get("feedback_description", ""),
            "feedback_submit_text": c.get("feedback_submit_text", "Submit Feedback"),
            "feedback_success_message": c.get("feedback_success_message", "Thank you! Your feedback has been submitted successfully."),
            "feedback_questions": build_feedback_questions_from_post(request),
        }

    if qr_type == "EVENT":
        return {
            "event_title": c.get("event_title", ""),
            "event_description": c.get("event_description", ""),
            "event_latitude": c.get("event_latitude", ""),
            "event_longitude": c.get("event_longitude", ""),
            "google_map_link": c.get("google_map_link", ""),
        }

    if qr_type == "IDCARD":
        return {
            "id_name": c.get("id_name", ""),
            "id_role": c.get("id_role", ""),
            "id_company": c.get("id_company", ""),
            "id_phone": c.get("id_phone", ""),
            "id_email": c.get("id_email", ""),
            "id_address": c.get("id_address", ""),

            "id_card_template": request.POST.get("id_card_template", "CURVE"),
            "id_card_size": request.POST.get("id_card_size", "VERTICAL"),
            "id_header_title": request.POST.get("id_header_title", ""),
            "id_header_subtitle": request.POST.get("id_header_subtitle", ""),
            "id_primary_color": request.POST.get("id_primary_color", "#0f766e"),
            "id_secondary_color": request.POST.get("id_secondary_color", "#14b8a6"),
            "id_card_background": request.POST.get("id_card_background", "#ffffff"),
            "id_text_color": request.POST.get("id_text_color", "#0f172a"),
            "id_muted_color": request.POST.get("id_muted_color", "#64748b"),
            "id_show_back": request.POST.get("id_show_back", "NO"),
            "id_terms": request.POST.get(
                "id_terms",
                "This card is property of the company. If found, please return to the office."
            ),
            "id_signature_label": request.POST.get("id_signature_label", "Authorized Signature"),
            "id_barcode_text": request.POST.get("id_barcode_text", ""),
        }

    if qr_type == "LANDING":
        def post_value(name, default=""):
            return request.POST.get(name, default)

        def landing_style(prefix, color="#111827", font_size="16", font_family="Inter", align="left", animation="FADE_UP"):
            return {
                f"{prefix}_color": post_value(f"{prefix}_color", color),
                f"{prefix}_font_size": post_value(f"{prefix}_font_size", font_size),
                f"{prefix}_font_family": post_value(f"{prefix}_font_family", font_family),
                f"{prefix}_align": post_value(f"{prefix}_align", align),
                f"{prefix}_animation": post_value(f"{prefix}_animation", animation),
            }

        payload = {
            "landing_headline": c.get("landing_headline", ""),
            "landing_subheadline": c.get("landing_subheadline", ""),
            "landing_overlay_text": c.get("landing_overlay_text", ""),
            "landing_overlay_subtext": c.get("landing_overlay_subtext", ""),
            "landing_show_hero_image": post_value("landing_show_hero_image", "YES"),
            "landing_show_overlay_text": post_value("landing_show_overlay_text", "YES"),
            "landing_show_overlay_subtext": post_value("landing_show_overlay_subtext", "YES"),
            "landing_description": c.get("landing_description", ""),
            "landing_paragraph_1": c.get("landing_paragraph_1", ""),
            "landing_paragraph_2": c.get("landing_paragraph_2", ""),
            "landing_paragraph_3": c.get("landing_paragraph_3", ""),
            "landing_cta_text": c.get("landing_cta_text", "Get Started"),
            "landing_cta_link": c.get("landing_cta_link", ""),
            "landing_second_button_text": c.get("landing_second_button_text", "Learn More"),
            "landing_second_button_link": c.get("landing_second_button_link", ""),
            "landing_feature_1": c.get("landing_feature_1", ""),
            "landing_feature_2": c.get("landing_feature_2", ""),
            "landing_feature_3": c.get("landing_feature_3", ""),
            "landing_extra_title_1": post_value("landing_extra_title_1", ""),
            "landing_extra_title_2": post_value("landing_extra_title_2", ""),
            "landing_extra_title_3": post_value("landing_extra_title_3", ""),
            "landing_extra_caption_1": c.get("landing_extra_caption_1", ""),
            "landing_extra_caption_2": c.get("landing_extra_caption_2", ""),
            "landing_extra_caption_3": c.get("landing_extra_caption_3", ""),
            "landing_loader_animation": c.get("landing_loader_animation", "FADE_UP"),
            "landing_scroll_animation": c.get("landing_scroll_animation", "FADE_UP"),
        }

        style_defaults = [
            ("landing_overlay_text_style", "#ffffff", "42", "Inter", "left", "FADE_UP"),
            ("landing_overlay_subtext_style", "#e2e8f0", "16", "Inter", "left", "FADE_UP"),
            ("landing_headline_style", "#111827", "38", "Inter", "left", "FADE_UP"),
            ("landing_subheadline_style", "#64748b", "16", "Inter", "left", "FADE_UP"),
            ("landing_description_style", "#111827", "16", "Inter", "left", "FADE_UP"),
            ("landing_paragraph_1_style", "#111827", "16", "Inter", "left", "FADE_UP"),
            ("landing_paragraph_2_style", "#111827", "16", "Inter", "left", "FADE_UP"),
            ("landing_paragraph_3_style", "#111827", "16", "Inter", "left", "FADE_UP"),
            ("landing_feature_1_style", "#111827", "16", "Inter", "left", "FADE_UP"),
            ("landing_feature_2_style", "#111827", "16", "Inter", "left", "FADE_UP"),
            ("landing_feature_3_style", "#111827", "16", "Inter", "left", "FADE_UP"),
            ("landing_extra_title_1_style", "#111827", "22", "Inter", "center", "FADE_UP"),
            ("landing_extra_title_2_style", "#111827", "22", "Inter", "center", "FADE_UP"),
            ("landing_extra_title_3_style", "#111827", "22", "Inter", "center", "FADE_UP"),
            ("landing_extra_caption_1_style", "#64748b", "15", "Inter", "center", "FADE_UP"),
            ("landing_extra_caption_2_style", "#64748b", "15", "Inter", "center", "FADE_UP"),
            ("landing_extra_caption_3_style", "#64748b", "15", "Inter", "center", "FADE_UP"),
        ]

        for prefix, color, size, family, align, animation in style_defaults:
            payload.update(landing_style(prefix, color, size, family, align, animation))

        return payload

    return {}


def validate_payload(qr_type, payload, form):
    if qr_type == "WEBSITE" and not payload.get("website_url"):
        return "Please enter website link."

    if qr_type == "TEXT" and not payload.get("text_content"):
        return "Please enter text."

    if qr_type == "IMAGE":
        existing = form.instance.uploaded_image if form.instance and form.instance.pk else None
        new_file = form.cleaned_data.get("uploaded_image")

        if not existing and not new_file:
            return "Please upload an image."

    if qr_type == "LINKS" and not payload.get("links"):
        return "Please add at least one link."

    if qr_type == "PRODUCT":
        if not payload.get("product_name"):
            return "Please enter product name."

    if qr_type == "FEEDBACK":
        if not payload.get("feedback_title"):
            return "Please enter feedback title."

        questions = payload.get("feedback_questions", [])

        if not questions:
            return "Please add at least one feedback question."

        return None


    if qr_type == "COUPON":

        if not payload.get("coupon_product_name"):
            return "Please enter product name."

        if not payload.get("coupon_code"):
            return "Please enter coupon code."

        return None
        

    if qr_type == "EVENT":
        if not payload.get("event_title"):
            return "Please enter event title."

        if not payload.get("event_latitude") or not payload.get("event_longitude"):
            return "Please enter latitude and longitude."

    if qr_type == "IDCARD":
        if not payload.get("id_name"):
            return "Please enter ID card name."

    if qr_type == "LANDING":
        if not payload.get("landing_headline"):
            return "Please enter landing page headline."

        existing_logo = form.instance.landing_logo if form.instance and form.instance.pk else None
        existing_hero = form.instance.landing_hero_image if form.instance and form.instance.pk else None

        new_logo = form.cleaned_data.get("landing_logo")
        new_hero = form.cleaned_data.get("landing_hero_image")

        if not existing_logo and not existing_hero and not new_logo and not new_hero:
            return "Please upload a logo or hero image for loading screen."

    return None


def get_allowed_qr_type_values_for_user(user):
    if user.is_staff or user.is_superuser:
        return [choice[0] for choice in QRCode.QR_TYPE_CHOICES]

    subscription = get_user_subscription(user)

    if hasattr(subscription, "get_allowed_qr_type_values"):
        return subscription.get_allowed_qr_type_values()

    allowed_qr_types = getattr(subscription, "allowed_qr_types", None)

    if isinstance(allowed_qr_types, list):
        valid_values = [choice[0] for choice in QRCode.QR_TYPE_CHOICES]
        return [item for item in allowed_qr_types if item in valid_values]

    return [choice[0] for choice in QRCode.QR_TYPE_CHOICES]


def get_allowed_qr_type_labels_for_user(user):
    allowed_values = get_allowed_qr_type_values_for_user(user)
    choice_map = dict(QRCode.QR_TYPE_CHOICES)

    return [
        choice_map.get(value, value)
        for value in allowed_values
        if value in choice_map
    ]


def apply_qr_type_permissions_to_form(user, form):
    form.fields["qr_type"].choices = QRCode.QR_TYPE_CHOICES
    return form


def user_can_create_selected_qr_type(user, qr_type):
    if user.is_staff or user.is_superuser:
        return True

    allowed_qr_types = get_allowed_qr_type_values_for_user(user)

    return qr_type in allowed_qr_types


@login_required
@subscription_required
def create_qr(request):
    return save_qr_form(request)


@login_required
@subscription_required
def edit_qr(request, pk):
    qr = get_object_or_404(QRCode, pk=pk, user=request.user)
    return save_qr_form(request, qr)


def save_qr_form(request, qr=None):
    if request.method == "POST":
        form = QRCodeForm(request.POST, request.FILES, instance=qr)
        form = apply_qr_type_permissions_to_form(request.user, form)

        if form.is_valid():
            selected_qr_type = form.cleaned_data["qr_type"]

            if not user_can_create_selected_qr_type(request.user, selected_qr_type):
                messages.error(
                    request,
                    "Subscription required for this QR type. Please upgrade your plan or contact admin."
                )
                return redirect("create_qr")

            payload = build_payload(form, request)
            error = validate_payload(selected_qr_type, payload, form)

            if error:
                messages.error(request, error)
            else:
                obj = form.save(commit=False)
                obj.user = request.user
                obj.data = payload
                obj.save()

                refresh_qr_image_with_current_domain(request, obj)

                messages.success(request, "QR code saved successfully.")
                return redirect("saved_qr_codes")
        else:
            messages.error(request, "Please check the form and try again.")
    else:
        form = QRCodeForm(instance=qr)
        form = apply_qr_type_permissions_to_form(request.user, form)

    existing_links = []

    if qr and qr.data:
        existing_links = qr.data.get("links", [])

    allowed_qr_type_values = get_allowed_qr_type_values_for_user(request.user)
    allowed_qr_type_labels = get_allowed_qr_type_labels_for_user(request.user)

    return render(
        request,
        "testapp/create_qr.html",
        {
            "form": form,
            "qr": qr,
            "existing_links": existing_links,
            "is_edit": qr is not None,
            "allowed_qr_type_values": allowed_qr_type_values,
            "allowed_qr_type_labels": allowed_qr_type_labels,
            "landing_font_families": get_landing_font_families_for_template(),
        },
    )


@require_POST
@login_required
@subscription_required
def delete_qr(request, pk):
    qr = get_object_or_404(QRCode, pk=pk, user=request.user)
    qr.delete()

    messages.success(request, "QR code deleted successfully.")
    return redirect("saved_qr_codes")


def get_client_ip(request):
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")

    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()

    return request.META.get("REMOTE_ADDR")


def public_qr_landing(request, slug):
    qr = get_object_or_404(QRCode, slug=slug, is_active=True)

    QRCode.objects.filter(pk=qr.pk).update(scans=F("scans") + 1)
    qr.refresh_from_db()

    QRScan.objects.create(
        qr=qr,
        ip_address=get_client_ip(request),
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:1000],
        referrer=request.META.get("HTTP_REFERER", "")[:1000],
    )

    payload = qr.data or {}

    if qr.qr_type == "WEBSITE":
        website_url = payload.get("website_url")

        if website_url:
            return redirect(website_url)

    return render(
        request,
        "testapp/public_landing.html",
        {
            "qr": qr,
            "payload": payload,
            "landing_font_families": get_landing_font_families_for_template(),
        },
    )


def is_admin_user(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


def floor_datetime(dt, bucket):
    if bucket == "minute":
        return dt.replace(second=0, microsecond=0)

    if bucket == "hour":
        return dt.replace(minute=0, second=0, microsecond=0)

    if bucket == "day":
        return dt.replace(hour=0, minute=0, second=0, microsecond=0)

    if bucket == "month":
        return dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    return dt


def add_bucket(dt, bucket):
    if bucket == "minute":
        return dt + timedelta(minutes=1)

    if bucket == "hour":
        return dt + timedelta(hours=1)

    if bucket == "day":
        return dt + timedelta(days=1)

    if bucket == "month":
        year = dt.year + (dt.month // 12)
        month = 1 if dt.month == 12 else dt.month + 1
        return dt.replace(year=year, month=month)

    return dt + timedelta(hours=1)


def format_bucket(dt, bucket):
    if bucket == "minute":
        return dt.strftime("%d %b %I:%M %p")

    if bucket == "hour":
        return dt.strftime("%d %b %I %p")

    if bucket == "day":
        return dt.strftime("%d %b")

    if bucket == "month":
        return dt.strftime("%b %Y")

    return dt.strftime("%d %b %I:%M %p")


def get_dashboard_range(request):
    now = timezone.now()
    range_key = request.GET.get("range", "24h")

    start_date_value = request.GET.get("start_date")
    end_date_value = request.GET.get("end_date")

    if range_key == "60m":
        return now - timedelta(minutes=60), now, "minute", range_key

    if range_key == "3h":
        return now - timedelta(hours=3), now, "minute", range_key

    if range_key == "6h":
        return now - timedelta(hours=6), now, "hour", range_key

    if range_key == "12h":
        return now - timedelta(hours=12), now, "hour", range_key

    if range_key == "24h":
        return now - timedelta(hours=24), now, "hour", range_key

    if range_key == "month":
        return now - timedelta(days=30), now, "day", range_key

    if range_key == "year":
        return now - timedelta(days=365), now, "month", range_key

    if range_key == "custom":
        start_date = parse_date(start_date_value or "")
        end_date = parse_date(end_date_value or "")

        if start_date and end_date:
            tz = timezone.get_current_timezone()

            start_dt = timezone.make_aware(
                datetime.combine(start_date, time.min),
                tz,
            )
            end_dt = timezone.make_aware(
                datetime.combine(end_date, time.max),
                tz,
            )

            total_seconds = (end_dt - start_dt).total_seconds()

            if total_seconds <= 6 * 60 * 60:
                bucket = "minute"
            elif total_seconds <= 3 * 24 * 60 * 60:
                bucket = "hour"
            elif total_seconds <= 120 * 24 * 60 * 60:
                bucket = "day"
            else:
                bucket = "month"

            return start_dt, end_dt, bucket, range_key

    return now - timedelta(hours=24), now, "hour", "24h"


def build_scan_chart(start_dt, end_dt, bucket):
    scan_qs = QRScan.objects.filter(
        scanned_at__gte=start_dt,
        scanned_at__lte=end_dt,
    )

    if bucket == "minute":
        trunc_func = TruncMinute("scanned_at")
    elif bucket == "hour":
        trunc_func = TruncHour("scanned_at")
    elif bucket == "day":
        trunc_func = TruncDay("scanned_at")
    else:
        trunc_func = TruncMonth("scanned_at")

    rows = (
        scan_qs
        .annotate(bucket_time=trunc_func)
        .values("bucket_time")
        .annotate(total=Count("id"))
        .order_by("bucket_time")
    )

    scan_map = {
        floor_datetime(row["bucket_time"], bucket): row["total"]
        for row in rows
    }

    labels = []
    data = []

    current = floor_datetime(start_dt, bucket)
    end_point = floor_datetime(end_dt, bucket)

    while current <= end_point:
        labels.append(format_bucket(current, bucket))
        data.append(scan_map.get(current, 0))
        current = add_bucket(current, bucket)

    return labels, data


@user_passes_test(is_admin_user, login_url="login")
def admin_analytics_dashboard(request):
    start_dt, end_dt, bucket, selected_range = get_dashboard_range(request)

    chart_labels, chart_data = build_scan_chart(start_dt, end_dt, bucket)

    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    inactive_users = User.objects.filter(is_active=False).count()

    total_qrs = QRCode.objects.count()
    active_qrs = QRCode.objects.filter(is_active=True).count()
    inactive_qrs = QRCode.objects.filter(is_active=False).count()

    all_time_scans = QRCode.objects.aggregate(total=Sum("scans"))["total"] or 0

    period_scans = QRScan.objects.filter(
        scanned_at__gte=start_dt,
        scanned_at__lte=end_dt,
    ).count()

    qr_type_display = dict(QRCode.QR_TYPE_CHOICES)

    qr_type_rows = (
        QRCode.objects
        .values("qr_type")
        .annotate(
            total_qrs=Count("id"),
            active_qrs=Count("id", filter=Q(is_active=True)),
            total_scans=Sum("scans"),
        )
        .order_by("-total_qrs")
    )

    qr_type_stats = []

    for row in qr_type_rows:
        qr_type_stats.append({
            "qr_type": row["qr_type"],
            "label": qr_type_display.get(row["qr_type"], row["qr_type"]),
            "total_qrs": row["total_qrs"],
            "active_qrs": row["active_qrs"],
            "total_scans": row["total_scans"] or 0,
        })

    period_type_rows = (
        QRScan.objects
        .filter(scanned_at__gte=start_dt, scanned_at__lte=end_dt)
        .values("qr__qr_type")
        .annotate(total=Count("id"))
        .order_by("-total")
    )

    type_chart_labels = []
    type_chart_data = []

    for row in period_type_rows:
        type_chart_labels.append(
            qr_type_display.get(row["qr__qr_type"], row["qr__qr_type"])
        )
        type_chart_data.append(row["total"])

    top_scan_users = (
        QRCode.objects
        .values("user__id", "user__username", "user__email")
        .annotate(total_scans=Sum("scans"), total_qrs=Count("id"))
        .order_by("-total_scans")[:10]
    )

    top_qr_creator_users = (
        QRCode.objects
        .values("user__id", "user__username", "user__email")
        .annotate(total_qrs=Count("id"), total_scans=Sum("scans"))
        .order_by("-total_qrs")[:10]
    )

    top_qrs = QRCode.objects.select_related("user").order_by("-scans")[:10]

    recent_scans = (
        QRScan.objects
        .select_related("qr", "qr__user")
        .order_by("-scanned_at")[:15]
    )

    return render(
        request,
        "testapp/admin_analytics_dashboard.html",
        {
            "selected_range": selected_range,
            "bucket": bucket,
            "start_dt": start_dt,
            "end_dt": end_dt,
            "total_users": total_users,
            "active_users": active_users,
            "inactive_users": inactive_users,
            "total_qrs": total_qrs,
            "active_qrs": active_qrs,
            "inactive_qrs": inactive_qrs,
            "all_time_scans": all_time_scans,
            "period_scans": period_scans,
            "qr_type_stats": qr_type_stats,
            "top_scan_users": top_scan_users,
            "top_qr_creator_users": top_qr_creator_users,
            "top_qrs": top_qrs,
            "recent_scans": recent_scans,
            "chart_labels": chart_labels,
            "chart_data": chart_data,
            "type_chart_labels": type_chart_labels,
            "type_chart_data": type_chart_data,
        },
    )


@user_passes_test(is_admin_user, login_url="login")
def admin_login_analytics(request):
    selected_days = request.GET.get("days", "30")

    activities = UserLoginActivity.objects.select_related("user").all()

    if selected_days != "all":
        try:
            days = int(selected_days)
        except ValueError:
            days = 30

        start_date = timezone.now() - timedelta(days=days)
        activities = activities.filter(login_at__gte=start_date)

    current_tz = timezone.get_current_timezone()

    total_logins = activities.count()
    unique_users = activities.values("user_id").distinct().count()
    today_logins = activities.filter(login_at__date=timezone.localdate()).count()
    google_logins = activities.filter(login_method="GOOGLE").count()
    email_logins = activities.filter(login_method="EMAIL").count()

    peak_hour_data = (
        activities
        .annotate(hour=ExtractHour("login_at", tzinfo=current_tz))
        .values("hour")
        .annotate(total=Count("id"))
        .order_by("-total")
        .first()
    )

    if peak_hour_data and peak_hour_data["hour"] is not None:
        peak_hour = f"{peak_hour_data['hour']:02d}:00"
        peak_hour_count = peak_hour_data["total"]
    else:
        peak_hour = "No data"
        peak_hour_count = 0

    hourly_raw = (
        activities
        .annotate(hour=ExtractHour("login_at", tzinfo=current_tz))
        .values("hour")
        .annotate(total=Count("id"))
        .order_by("hour")
    )

    max_hour_count = max([item["total"] for item in hourly_raw], default=1)

    hourly_stats = []

    for item in hourly_raw:
        hour = item["hour"]
        total = item["total"]

        hourly_stats.append({
            "hour": hour,
            "hour_label": f"{hour:02d}:00" if hour is not None else "Unknown",
            "total": total,
            "percent": round((total / max_hour_count) * 100, 2),
        })

    daily_stats = (
        activities
        .annotate(day=TruncDate("login_at", tzinfo=current_tz))
        .values("day")
        .annotate(total=Count("id"))
        .order_by("-day")[:14]
    )

    top_users = (
        activities
        .values("user_id", "username", "email", "full_name")
        .annotate(total=Count("id"))
        .order_by("-total")[:10]
    )

    recent_logins = activities[:100]

    context = {
        "selected_days": selected_days,
        "total_logins": total_logins,
        "unique_users": unique_users,
        "today_logins": today_logins,
        "google_logins": google_logins,
        "email_logins": email_logins,
        "peak_hour": peak_hour,
        "peak_hour_count": peak_hour_count,
        "hourly_stats": hourly_stats,
        "daily_stats": daily_stats,
        "top_users": top_users,
        "recent_logins": recent_logins,
    }

    return render(request, "testapp/admin_login_analytics.html", context)


SUBSCRIPTION_PLANS = {
    "MONTHLY": {
        "name": "Monthly Plan",
        "amount": 500,
        "duration": "1 Month",
        "description": "Recharge monthly and continue creating QR codes.",
    },
    "YEARLY": {
        "name": "Yearly Plan",
        "amount": 5500,
        "duration": "1 Year",
        "description": "Best value plan for full year QR access.",
    },
}


@login_required
def subscription_plans(request):
    subscription = get_user_subscription(request.user)
    subscription_setting = SubscriptionSetting.get_solo()

    is_lifetime_access = bool(getattr(subscription, "is_lifetime_access", False))
    is_paid_active = subscription.is_paid_active()
    is_trial_active = subscription.is_trial_active()
    has_access = subscription.has_active_access()
    days_remaining = subscription.days_remaining()
    access_end_at = subscription.access_end_at()

    context = {
        "subscription": subscription,
        "subscription_setting": subscription_setting,
        "subscription_default_trial_days": subscription_setting.free_trial_days,
        "has_access": has_access,
        "days_remaining": days_remaining,
        "access_end_at": access_end_at,
        "is_lifetime_access": is_lifetime_access,
        "is_paid_active": is_paid_active,
        "is_trial_active": is_trial_active,
        "plans": SUBSCRIPTION_PLANS,
    }

    return render(request, "testapp/subscription_plans.html", context)


@login_required
@require_POST
def create_subscription_order(request):
    plan = request.POST.get("plan")

    if plan not in SUBSCRIPTION_PLANS:
        messages.error(request, "Invalid subscription plan selected.")
        return redirect("subscription_plans")

    plan_data = SUBSCRIPTION_PLANS[plan]
    amount_rupees = plan_data["amount"]
    amount_paise = amount_rupees * 100

    client = razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )

    receipt = f"sub_{request.user.id}_{uuid.uuid4().hex[:20]}"

    razorpay_order = client.order.create({
        "amount": amount_paise,
        "currency": "INR",
        "receipt": receipt,
        "payment_capture": 1,
        "notes": {
            "user_id": str(request.user.id),
            "username": request.user.username,
            "email": request.user.email or "",
            "plan": plan,
        },
    })

    payment = SubscriptionPayment.objects.create(
        user=request.user,
        plan=plan,
        amount=amount_rupees,
        razorpay_order_id=razorpay_order["id"],
        status="CREATED",
    )

    context = {
        "payment": payment,
        "plan": plan,
        "plan_data": plan_data,
        "razorpay_order_id": razorpay_order["id"],
        "razorpay_key_id": settings.RAZORPAY_KEY_ID,
        "amount_paise": amount_paise,
        "amount_rupees": amount_rupees,
        "currency": "INR",
        "user_email": request.user.email or "",
        "user_name": request.user.get_full_name() or request.user.username,
    }

    return render(request, "testapp/subscription_checkout.html", context)


@login_required
@require_POST
def verify_subscription_payment(request):
    razorpay_order_id = request.POST.get("razorpay_order_id")
    razorpay_payment_id = request.POST.get("razorpay_payment_id")
    razorpay_signature = request.POST.get("razorpay_signature")

    payment = get_object_or_404(
        SubscriptionPayment,
        user=request.user,
        razorpay_order_id=razorpay_order_id,
    )

    if payment.status == "SUCCESS":
        messages.success(request, "Your subscription is already active.")
        return redirect("dashboard")

    client = razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )

    params_dict = {
        "razorpay_order_id": razorpay_order_id,
        "razorpay_payment_id": razorpay_payment_id,
        "razorpay_signature": razorpay_signature,
    }

    try:
        client.utility.verify_payment_signature(params_dict)
    except Exception:
        payment.status = "FAILED"
        payment.razorpay_payment_id = razorpay_payment_id or ""
        payment.razorpay_signature = razorpay_signature or ""
        payment.save()

        messages.error(request, "Payment verification failed. Please try again.")
        return redirect("subscription_plans")

    subscription, paid_from, paid_until = extend_subscription(
        request.user,
        payment.plan,
    )

    payment.status = "SUCCESS"
    payment.razorpay_payment_id = razorpay_payment_id
    payment.razorpay_signature = razorpay_signature
    payment.paid_from = paid_from
    payment.paid_until = paid_until
    payment.paid_at = timezone.now()
    payment.save()

    messages.success(
        request,
        f"Payment successful. Your {payment.get_plan_display()} subscription is active.",
    )

    return redirect("dashboard")


@user_passes_test(is_admin_user, login_url="login")
def admin_subscription_management(request):
    def parse_days(value, default=0):
        try:
            days = int(value or default)
        except ValueError:
            days = default

        if days < 0:
            days = 0

        return days

    def subscription_has_field(subscription, field_name):
        return any(field.name == field_name for field in subscription._meta.fields)

    def set_subscription_field(subscription, field_name, value):
        if subscription_has_field(subscription, field_name):
            setattr(subscription, field_name, value)
            return True

        return False

    def is_lifetime(subscription):
        return bool(getattr(subscription, "is_lifetime_access", False))

    def force_subscription_end(subscription, end_at):
        subscription.trial_ends_at = end_at
        subscription.paid_until = end_at

        if subscription_has_field(subscription, "current_plan"):
            if hasattr(subscription, "PLAN_CHOICES"):
                valid_plans = [choice[0] for choice in subscription.PLAN_CHOICES]
                if "CUSTOM" in valid_plans:
                    subscription.current_plan = "CUSTOM"

        if end_at > timezone.now():
            subscription.is_blocked = False

        subscription.save()

    qr_type_choices = QRCode.QR_TYPE_CHOICES
    valid_qr_type_values = [choice[0] for choice in qr_type_choices]
    subscription_setting = SubscriptionSetting.get_solo()

    def normal_users_queryset():
        users_qs = User.objects.filter(is_staff=False, is_superuser=False)

        if not request.user.is_superuser:
            users_qs = users_qs.filter(is_superuser=False)

        return users_qs

    def update_trial_for_subscription(subscription, days, mode="set"):
        now = timezone.now()

        if is_lifetime(subscription):
            return

        if mode == "set":
            if days > 0:
                new_end = now + timedelta(days=days)
            else:
                new_end = now - timedelta(minutes=1)

            subscription.trial_started_at = now

        elif mode == "add":
            current_end = subscription.trial_ends_at or now

            if current_end and current_end > now:
                new_end = current_end + timedelta(days=days)
            else:
                new_end = now + timedelta(days=days)

        elif mode == "reduce":
            current_end = subscription.trial_ends_at or now
            new_end = current_end - timedelta(days=days)

            if new_end <= now:
                new_end = now - timedelta(minutes=1)
        else:
            return

        subscription.trial_ends_at = new_end

        if subscription_has_field(subscription, "current_plan"):
            valid_plans = [choice[0] for choice in subscription.PLAN_CHOICES]
            if "FREE_TRIAL" in valid_plans and not subscription.is_paid_active():
                subscription.current_plan = "FREE_TRIAL"

        if subscription.is_paid_active():
            subscription.is_blocked = False
        elif new_end > now:
            subscription.is_blocked = False
        else:
            subscription.is_blocked = True

        subscription.save()

    if request.method == "POST":
        user_id = request.POST.get("user_id")
        action = request.POST.get("action")

        global_trial_actions = [
            "update_default_trial_days",
            "set_trial_days_all",
            "add_trial_days_all",
            "reduce_trial_days_all",
        ]

        if action in global_trial_actions:
            days = parse_days(request.POST.get("days"), 0)

            if action == "update_default_trial_days":
                subscription_setting.free_trial_days = days
                subscription_setting.save()

                messages.success(
                    request,
                    f"Default free trial changed to {days} days. New users will get {days} days trial."
                )
                return redirect("admin_subscription_management")

            users_qs = normal_users_queryset()
            updated_count = 0

            for selected_user in users_qs:
                subscription = get_user_subscription(selected_user)

                if action == "set_trial_days_all":
                    update_trial_for_subscription(subscription, days, mode="set")

                elif action == "add_trial_days_all":
                    if days <= 0:
                        messages.error(request, "Please enter days to add.")
                        return redirect("admin_subscription_management")

                    update_trial_for_subscription(subscription, days, mode="add")

                elif action == "reduce_trial_days_all":
                    if days <= 0:
                        messages.error(request, "Please enter days to reduce.")
                        return redirect("admin_subscription_management")

                    update_trial_for_subscription(subscription, days, mode="reduce")

                updated_count += 1

            if action == "set_trial_days_all":
                messages.success(request, f"Free trial set to {days} days for {updated_count} users.")

            elif action == "add_trial_days_all":
                messages.success(request, f"{days} trial days added for {updated_count} users.")

            elif action == "reduce_trial_days_all":
                messages.success(request, f"{days} trial days reduced for {updated_count} users.")

            return redirect("admin_subscription_management")

        target_user = get_object_or_404(User, id=user_id)

        if target_user.is_superuser and not request.user.is_superuser:
            messages.error(request, "Only super admin can manage another super admin.")
            return redirect("admin_subscription_management")

        if target_user == request.user and action in ["disable_login", "block_operations"]:
            messages.error(request, "You cannot block or disable your own admin account.")
            return redirect("admin_subscription_management")

        subscription = get_user_subscription(target_user)
        now = timezone.now()
        days = parse_days(request.POST.get("days"), 0)

        if action == "set_days":
            set_subscription_field(subscription, "is_lifetime_access", False)

            if days <= 0:
                end_at = now - timedelta(minutes=1)
                subscription.is_blocked = True
            else:
                end_at = now + timedelta(days=days)
                subscription.is_blocked = False

            force_subscription_end(subscription, end_at)
            messages.success(request, f"{target_user.username} now has {days} days remaining.")

        elif action == "add_days":
            if days <= 0:
                messages.error(request, "Please enter days to add.")
                return redirect("admin_subscription_management")

            set_subscription_field(subscription, "is_lifetime_access", False)

            current_end = subscription.access_end_at()

            if current_end and current_end > now:
                new_end = current_end + timedelta(days=days)
            else:
                new_end = now + timedelta(days=days)

            force_subscription_end(subscription, new_end)
            messages.success(request, f"{days} days added for {target_user.username}.")

        elif action == "reduce_days":
            if days <= 0:
                messages.error(request, "Please enter days to reduce.")
                return redirect("admin_subscription_management")

            set_subscription_field(subscription, "is_lifetime_access", False)

            current_end = subscription.access_end_at()

            if current_end:
                new_end = current_end - timedelta(days=days)
            else:
                new_end = now - timedelta(minutes=1)

            if new_end <= now:
                new_end = now - timedelta(minutes=1)
                subscription.is_blocked = True

            force_subscription_end(subscription, new_end)
            messages.success(request, f"{days} days reduced for {target_user.username}.")

        elif action == "enable_lifetime":
            if set_subscription_field(subscription, "is_lifetime_access", True):
                subscription.is_blocked = False

                if subscription_has_field(subscription, "current_plan"):
                    valid_plans = [choice[0] for choice in subscription.PLAN_CHOICES]
                    if "LIFETIME" in valid_plans:
                        subscription.current_plan = "LIFETIME"

                subscription.save()
                messages.success(request, f"Lifetime access enabled for {target_user.username}.")
            else:
                messages.error(
                    request,
                    "Lifetime field is missing. Add is_lifetime_access to UserSubscription model and run migrations."
                )

        elif action == "disable_lifetime":
            if set_subscription_field(subscription, "is_lifetime_access", False):
                if subscription_has_field(subscription, "current_plan"):
                    valid_plans = [choice[0] for choice in subscription.PLAN_CHOICES]
                    if "CUSTOM" in valid_plans:
                        subscription.current_plan = "CUSTOM"

                if not subscription.has_active_access():
                    subscription.is_blocked = True

                subscription.save()
                messages.success(request, f"Lifetime access disabled for {target_user.username}.")
            else:
                messages.error(
                    request,
                    "Lifetime field is missing. Add is_lifetime_access to UserSubscription model and run migrations."
                )

        elif action == "update_qr_types":
            selected_qr_types = request.POST.getlist("allowed_qr_types")

            cleaned_qr_types = [
                item for item in selected_qr_types
                if item in valid_qr_type_values
            ]

            if set_subscription_field(subscription, "allowed_qr_types", cleaned_qr_types):
                subscription.save()
                messages.success(request, f"QR type permissions updated for {target_user.username}.")
            else:
                messages.error(
                    request,
                    "Allowed QR type field is missing. Add allowed_qr_types to UserSubscription model and run migrations."
                )

        elif action == "block_operations":
            subscription.is_blocked = True
            subscription.save()
            messages.success(request, f"QR operations blocked for {target_user.username}.")

        elif action == "unblock_operations":
            subscription.is_blocked = False

            if not is_lifetime(subscription) and not subscription.is_trial_active() and not subscription.is_paid_active():
                end_at = now + timedelta(days=subscription_setting.free_trial_days)
                subscription.trial_ends_at = end_at
                subscription.paid_until = end_at

                if subscription_has_field(subscription, "current_plan"):
                    valid_plans = [choice[0] for choice in subscription.PLAN_CHOICES]
                    if "CUSTOM" in valid_plans:
                        subscription.current_plan = "CUSTOM"

            subscription.save()
            messages.success(request, f"QR operations unblocked for {target_user.username}.")

        elif action == "disable_login":
            target_user.is_active = False
            target_user.save()
            messages.success(request, f"Login disabled for {target_user.username}.")

        elif action == "enable_login":
            target_user.is_active = True
            target_user.save()
            messages.success(request, f"Login enabled for {target_user.username}.")

        else:
            messages.error(request, "Invalid action.")

        return redirect("admin_subscription_management")

    search_query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "all")

    users = User.objects.all().order_by("-date_joined")

    if not request.user.is_superuser:
        users = users.filter(is_superuser=False)

    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )

    rows = []

    for selected_user in users:
        subscription = get_user_subscription(selected_user)
        has_access = subscription.has_active_access()
        days_remaining = subscription.days_remaining()
        access_end_at = subscription.access_end_at()
        lifetime_enabled = is_lifetime(subscription)

        if status_filter == "active" and not has_access:
            continue

        if status_filter == "expired" and has_access:
            continue

        if status_filter == "blocked" and not subscription.is_blocked:
            continue

        if status_filter == "login_disabled" and selected_user.is_active:
            continue

        if not selected_user.is_active:
            status_label = "Login Disabled"
            status_class = "login-disabled"
        elif subscription.is_blocked:
            status_label = "Operations Blocked"
            status_class = "blocked"
        elif lifetime_enabled:
            status_label = "Lifetime"
            status_class = "active"
        elif has_access:
            status_label = "Active"
            status_class = "active"
        else:
            status_label = "Expired"
            status_class = "expired"

        allowed_qr_type_values = get_allowed_qr_type_values_for_user(selected_user)
        allowed_qr_type_labels = get_allowed_qr_type_labels_for_user(selected_user)

        rows.append({
            "user": selected_user,
            "subscription": subscription,
            "has_access": has_access,
            "days_remaining": days_remaining,
            "access_end_at": access_end_at,
            "is_lifetime_access": lifetime_enabled,
            "allowed_qr_type_values": allowed_qr_type_values,
            "allowed_qr_type_labels": allowed_qr_type_labels,
            "status_label": status_label,
            "status_class": status_class,
        })

    context = {
        "rows": rows,
        "qr_type_choices": qr_type_choices,
        "search_query": search_query,
        "status_filter": status_filter,
        "total_rows": len(rows),
        "subscription_setting": subscription_setting,
    }

    return render(request, "testapp/admin_subscription_management.html", context)




# Add these imports in testapp/views.py
# import csv
# from django.http import HttpResponse
# from .forms import SignUpForm, QRCodeForm, ContactQueryForm
# from .models import ContactQuery


def contact_page(request):
    if request.method == "POST":
        form = ContactQueryForm(request.POST)

        if form.is_valid():
            query = form.save(commit=False)

            if request.user.is_authenticated:
                query.user = request.user

            query.ip_address = get_client_ip(request)
            query.user_agent = request.META.get("HTTP_USER_AGENT", "")[:1000]
            query.save()

            messages.success(request, "Your query submitted successfully. We will contact you soon.")
            return redirect("contact_page")
    else:
        form = ContactQueryForm()

    return render(request, "testapp/contact.html", {"form": form})


@user_passes_test(is_admin_user, login_url="login")
def admin_queries(request):
    search_query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "ALL")

    queries = ContactQuery.objects.select_related("user").all()

    if search_query:
        queries = queries.filter(
            Q(name__icontains=search_query) |
            Q(mobile_number__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(reason__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__email__icontains=search_query)
        )

    if status_filter != "ALL":
        queries = queries.filter(status=status_filter)

    total_queries = ContactQuery.objects.count()
    new_queries = ContactQuery.objects.filter(status="NEW").count()
    contacted_queries = ContactQuery.objects.filter(status="CONTACTED").count()
    closed_queries = ContactQuery.objects.filter(status="CLOSED").count()
    registered_queries = ContactQuery.objects.filter(user__isnull=False).count()
    guest_queries = ContactQuery.objects.filter(user__isnull=True).count()

    return render(request, "testapp/admin_queries.html", {
        "queries": queries,
        "search_query": search_query,
        "status_filter": status_filter,
        "total_queries": total_queries,
        "new_queries": new_queries,
        "contacted_queries": contacted_queries,
        "closed_queries": closed_queries,
        "registered_queries": registered_queries,
        "guest_queries": guest_queries,
        "status_choices": ContactQuery.STATUS_CHOICES,
    })


@user_passes_test(is_admin_user, login_url="login")
def admin_query_detail(request, pk):
    query = get_object_or_404(ContactQuery, pk=pk)

    if request.method == "POST":
        query.status = request.POST.get("status", query.status)
        query.admin_note = request.POST.get("admin_note", "")
        query.save()
        messages.success(request, "Query updated successfully.")
        return redirect("admin_query_detail", pk=query.pk)

    return render(request, "testapp/admin_query_detail.html", {"query": query})


@user_passes_test(is_admin_user, login_url="login")
def export_contact_queries_excel(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="contact_queries.csv"'

    writer = csv.writer(response)
    writer.writerow(["Name", "Mobile Number", "Email", "Reason", "Status", "Admin Note", "Created At"])

    for query in ContactQuery.objects.all().order_by("-created_at"):
        writer.writerow([
            query.name,
            query.mobile_number,
            query.email,
            query.reason,
            query.get_status_display(),
            query.admin_note,
            query.created_at.strftime("%d-%m-%Y %I:%M %p"),
        ])

    return response


@user_passes_test(is_admin_user, login_url="login")
def admin_user_detail(request, user_id):
    user = get_object_or_404(User, id=user_id)

    subscription = get_user_subscription(user)

    qr_count = QRCode.objects.filter(user=user).count()

    total_scans = (
        QRCode.objects
        .filter(user=user)
        .aggregate(total=Sum("scans"))
        .get("total")
        or 0
    )

    queries_count = ContactQuery.objects.filter(user=user).count()

    return render(
        request,
        "testapp/admin_user_detail.html",
        {
            "selected_user": user,
            "subscription": subscription,
            "qr_count": qr_count,
            "total_scans": total_scans,
            "queries_count": queries_count,
        },
    )








import csv
import re
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_protect


def build_feedback_questions_from_post(request):
    questions = []

    question_texts = (
        request.POST.getlist("feedback_question_text[]")
        or request.POST.getlist("feedback_question_text")
        or request.POST.getlist("question_text[]")
        or request.POST.getlist("question_text")
    )

    # Your create_qr.html uses feedback_answer_type[]
    # Older versions used feedback_question_type[]. Support both.
    question_types = (
        request.POST.getlist("feedback_answer_type[]")
        or request.POST.getlist("feedback_answer_type")
        or request.POST.getlist("feedback_question_type[]")
        or request.POST.getlist("feedback_question_type")
        or request.POST.getlist("question_type[]")
        or request.POST.getlist("question_type")
    )

    # Your create_qr.html uses feedback_required[] with YES/NO values.
    # Older versions used checkbox style feedback_question_required[]. Support both.
    required_values = (
        request.POST.getlist("feedback_required[]")
        or request.POST.getlist("feedback_required")
        or request.POST.getlist("feedback_question_required[]")
        or request.POST.getlist("feedback_question_required")
        or request.POST.getlist("question_required[]")
        or request.POST.getlist("question_required")
    )

    validation_values = (
        request.POST.getlist("feedback_validation_type[]")
        or request.POST.getlist("feedback_validation_type")
    )

    allowed_types = {"TEXT", "NAME", "EMAIL", "INDIAN_MOBILE", "NUMBER", "RATING"}

    for index, text in enumerate(question_texts):
        text = (text or "").strip()

        if not text:
            continue

        q_type = question_types[index] if index < len(question_types) else "TEXT"
        q_type = (q_type or "TEXT").upper().strip()

        # If a template sends answer type as TEXT and separate validation type, use validation.
        if q_type in ["ANSWER", "ANY", "TEXT"] and index < len(validation_values):
            validation_type = (validation_values[index] or "TEXT").upper().strip()
            if validation_type in allowed_types:
                q_type = validation_type

        if q_type not in allowed_types:
            q_type = "TEXT"

        # Select dropdown mode: feedback_required[] = YES/NO for each row.
        if index < len(required_values) and str(required_values[index]).upper() in ["YES", "NO"]:
            is_required = str(required_values[index]).upper() == "YES"
        else:
            # Checkbox fallback mode.
            normalized_required = [str(v).upper() for v in required_values]
            is_required = (
                str(index) in required_values
                or f"q{index}" in required_values
                or f"q{index + 1}" in required_values
                or "ON" in normalized_required
                or "YES" in normalized_required
            )

        questions.append({
            "id": f"q{len(questions) + 1}",
            "text": text,
            "type": q_type,
            "answer_type": q_type,
            "required": "YES" if is_required else "NO",
        })

    return questions

def validate_feedback_answer(question, value):
    value = (value or "").strip()
    q_type = (question.get("type") or question.get("answer_type") or "TEXT").upper()
    required_value = question.get("required", "YES")
    is_required = str(required_value).upper() not in ["NO", "FALSE", "0", "NONE", ""]

    if is_required and not value:
        return "This field is required."

    if not value:
        return None

    if q_type == "NAME":
        if not re.match(r"^[A-Za-z .]{2,80}$", value):
            return "Please enter a valid name. Numbers are not allowed."

    if q_type == "EMAIL":
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value):
            return "Please enter a valid email address."

    if q_type == "INDIAN_MOBILE":
        if not re.match(r"^[6-9]\d{9}$", value):
            return "Please enter a valid 10-digit Indian mobile number."

    if q_type == "NUMBER":
        if not re.match(r"^\d+(\.\d+)?$", value):
            return "Only numbers are allowed."

    if q_type == "RATING":
        if value not in ["1", "2", "3", "4", "5"]:
            return "Please select rating between 1 and 5."

    return None


@csrf_protect
def submit_feedback_response(request, slug):
    qr = get_object_or_404(QRCode, slug=slug, is_active=True, qr_type="FEEDBACK")
    payload = qr.data or {}
    questions = payload.get("feedback_questions", [])

    errors = {}
    submitted_data = {}
    rating_values = []

    if request.method == "POST":
        for question in questions:
            qid = question.get("id")
            value = request.POST.get(qid, "").strip()
            error = validate_feedback_answer(question, value)

            if error:
                errors[qid] = error
            else:
                q_type = (question.get("type") or question.get("answer_type") or "TEXT").upper()
                submitted_data[qid] = {
                    "question": question.get("text", ""),
                    "type": q_type,
                    "answer_type": q_type,
                    "answer": value,
                }
                if q_type == "RATING" and value:
                    rating_values.append(int(value))

        if not errors:
            average_rating = None
            if rating_values:
                average_rating = round(sum(rating_values) / len(rating_values), 2)

            FeedbackResponse.objects.create(
                qr=qr,
                submitted_data=submitted_data,
                average_rating=average_rating,
                ip_address=get_client_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", "")[:1000],
            )

            return render(request, "testapp/feedback_success.html", {
                "qr": qr,
                "message": payload.get("feedback_success_message", "Thank you! Your feedback has been submitted successfully."),
            })

    return render(request, "testapp/public_feedback_form.html", {
        "qr": qr,
        "payload": payload,
        "questions": questions,
        "errors": errors,
        "posted": request.POST,
    })


@login_required
@subscription_required
def feedback_responses(request, qr_id):
    qr = get_object_or_404(QRCode, id=qr_id, user=request.user, qr_type="FEEDBACK")
    responses = qr.feedback_responses.all()

    search_query = request.GET.get("q", "").strip()
    start_date = request.GET.get("start_date", "").strip()
    end_date = request.GET.get("end_date", "").strip()
    rating_filter = request.GET.get("rating", "").strip()

    if search_query:
        responses = responses.filter(submitted_data__icontains=search_query)

    if start_date:
        responses = responses.filter(created_at__date__gte=start_date)

    if end_date:
        responses = responses.filter(created_at__date__lte=end_date)

    if rating_filter:
        try:
            rating_number = int(rating_filter)
            responses = responses.filter(average_rating__gte=rating_number, average_rating__lt=rating_number + 1)
        except ValueError:
            pass

    return render(request, "testapp/feedback_responses.html", {
        "qr": qr,
        "responses": responses,
        "search_query": search_query,
        "start_date": start_date,
        "end_date": end_date,
        "rating_filter": rating_filter,
        "total_responses": responses.count(),
    })


@login_required
@subscription_required
def feedback_response_detail(request, response_id):
    response = get_object_or_404(
        FeedbackResponse,
        id=response_id,
        qr__user=request.user,
    )

    return render(request, "testapp/feedback_response_detail.html", {
        "response": response,
        "qr": response.qr,
    })


@login_required
@subscription_required
def export_feedback_responses_excel(request, qr_id):
    qr = get_object_or_404(QRCode, id=qr_id, user=request.user, qr_type="FEEDBACK")
    questions = (qr.data or {}).get("feedback_questions", [])
    responses = qr.feedback_responses.all()

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="feedback_{qr.id}.csv"'

    writer = csv.writer(response)
    header = ["Submitted At", "Average Rating"] + [q.get("text", "Question") for q in questions]
    writer.writerow(header)

    for item in responses:
        row = [
            item.created_at.strftime("%d-%m-%Y %I:%M %p"),
            item.average_rating or "",
        ]
        data = item.submitted_data or {}
        for q in questions:
            qid = q.get("id")
            row.append(data.get(qid, {}).get("answer", ""))
        writer.writerow(row)

    return response

