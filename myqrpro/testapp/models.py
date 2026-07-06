import uuid
from io import BytesIO

import qrcode
from PIL import Image, ImageDraw, ImageFont, ImageColor

from django.db import models
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.contrib.staticfiles import finders
from django.utils import timezone


def qr_upload_path(instance, filename):
    return f"qr_codes/{instance.user.id}/{filename}"


def content_upload_path(instance, filename):
    return f"qr_content/{instance.user.id}/{instance.slug}/{filename}"




class LandingFontFamily(models.Model):
    name = models.CharField(
        max_length=80,
        unique=True,
        help_text="Display name shown in font dropdown, example: Roboto",
    )
    css_family = models.CharField(
        max_length=120,
        help_text="CSS font-family value, example: Roboto or Playfair Display",
    )
    google_import_url = models.URLField(
        blank=True,
        help_text="Optional Google Fonts CSS URL. Example: https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap",
    )
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name = "Landing Font Family"
        verbose_name_plural = "Landing Font Families"

    def __str__(self):
        return self.name


def get_default_landing_font_choices():
    return [
        ("Inter", "Inter"),
        ("Poppins", "Poppins"),
        ("Playfair Display", "Playfair Display"),
        ("Georgia", "Georgia"),
        ("Arial", "Arial"),
        ("Times New Roman", "Times New Roman"),
    ]


def get_active_landing_font_choices():
    default_choices = get_default_landing_font_choices()

    try:
        admin_choices = [
            (font.css_family, font.name)
            for font in LandingFontFamily.objects.filter(is_active=True).order_by("sort_order", "name")
        ]
    except Exception:
        admin_choices = []

    seen = set()
    final_choices = []

    for value, label in default_choices + admin_choices:
        if value not in seen:
            seen.add(value)
            final_choices.append((value, label))

    return final_choices


def default_allowed_qr_types():
    return [
        "WEBSITE",
        "TEXT",
        "IMAGE",
        "LINKS",
        "PRODUCT",
        "EVENT",
        "IDCARD",
        "LANDING",
        "COUPON",
        "FEEDBACK"
    ]


class QRCode(models.Model):
    QR_TYPE_CHOICES = (
        ("WEBSITE", "Website"),
        ("TEXT", "Text"),
        ("IMAGE", "Image"),
        ("LINKS", "List of Links"),
        ("PRODUCT", "Product Card"),
        ("EVENT", "Event"),
        ("IDCARD", "ID Card"),
        ("LANDING", "Landing Page"),
        ("COUPON", "Coupon QR"),
        ("FEEDBACK", "Feedback Form")
    )

    QR_STYLE_CHOICES = (
        ("SQUARE", "Square"),
        ("ROUNDED", "Rounded"),
        ("DOTS", "Dots"),
    )

    BACKGROUND_STYLE_CHOICES = (
        ("SOLID", "Solid Background"),
        ("GRADIENT", "Gradient Background"),
    )

    LANDING_FONT_CHOICES = (
        ("Inter", "Inter"),
        ("Poppins", "Poppins"),
        ("Playfair Display", "Playfair Display"),
        ("Georgia", "Georgia"),
        ("Arial", "Arial"),
        ("Times New Roman", "Times New Roman"),
    )

    LANDING_GRADIENT_DIRECTION_CHOICES = (
        ("135deg", "Diagonal"),
        ("to right", "Left to Right"),
        ("to bottom", "Top to Bottom"),
        ("to top", "Bottom to Top"),
    )

    QR_FRAME_CHOICES = (
        ("NONE", "No Frame"),
        ("SCAN_BOX", "Scan Box"),
        ("MAIL", "Mail Letter"),
        ("HAND", "Hand Holding"),
        ("BADGE", "Badge"),
        ("TICKET", "Ticket"),
        ("ROUND", "Round Label"),
        ("POSTER", "Poster"),
    )

    QR_SHAPE_CHOICES = (
        ("SQUARE", "Square"),
        ("ROUNDED", "Rounded"),
        ("CIRCLE", "Circle"),
        ("DIAMOND", "Diamond"),
        ("DOTS", "Dots"),
    )

    QR_LOGO_CHOICES = (
        ("NONE", "No Logo"),
        ("WHATSAPP", "WhatsApp"),
        ("LINK", "Link"),
        ("LOCATION", "Location"),
        ("WIFI", "WiFi"),
        ("EMAIL", "Email"),
        ("ID", "ID Card"),
        ("SHOP", "Shop"),
        ("UPLOAD", "Upload Logo"),
    )

    qr_frame_style = models.CharField(
        max_length=30,
        choices=QR_FRAME_CHOICES,
        default="SCAN_BOX",
    )
    qr_frame_text = models.CharField(
        max_length=60,
        default="Scan me!",
        blank=True,
    )
    qr_frame_color = models.CharField(max_length=20, default="#000000")
    qr_frame_text_color = models.CharField(max_length=20, default="#FFFFFF")
    qr_frame_background_color = models.CharField(max_length=20, default="#FFFFFF")

    qr_shape_style = models.CharField(
        max_length=30,
        choices=QR_SHAPE_CHOICES,
        default="SQUARE",
    )

    qr_eye_border_color = models.CharField(max_length=20, default="#000000")
    qr_eye_center_color = models.CharField(max_length=20, default="#000000")

    qr_logo_type = models.CharField(
        max_length=30,
        choices=QR_LOGO_CHOICES,
        default="NONE",
    )
    qr_logo_upload = models.ImageField(
        upload_to="qr_center_logos/",
        blank=True,
        null=True,
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="qr_codes")
    title = models.CharField(max_length=150)
    slug = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    qr_type = models.CharField(max_length=20, choices=QR_TYPE_CHOICES)
    data = models.JSONField(default=dict, blank=True)

    uploaded_image = models.ImageField(upload_to=content_upload_path, blank=True, null=True)
    product_image = models.ImageField(upload_to=content_upload_path, blank=True, null=True)
    id_photo = models.ImageField(upload_to=content_upload_path, blank=True, null=True)
    id_signature = models.ImageField(upload_to=content_upload_path, blank=True, null=True)

    landing_logo = models.ImageField(upload_to=content_upload_path, blank=True, null=True)
    landing_hero_image = models.ImageField(upload_to=content_upload_path, blank=True, null=True)
    landing_extra_image_1 = models.ImageField(upload_to=content_upload_path, blank=True, null=True)
    landing_extra_image_2 = models.ImageField(upload_to=content_upload_path, blank=True, null=True)
    landing_extra_image_3 = models.ImageField(upload_to=content_upload_path, blank=True, null=True)

    coupon_image = models.ImageField(upload_to=content_upload_path, blank=True, null=True)

    qr_image = models.ImageField(upload_to=qr_upload_path, blank=True, null=True)

    qr_foreground_color = models.CharField(max_length=20, default="#111827")
    qr_background_color = models.CharField(max_length=20, default="#ffffff")
    qr_style = models.CharField(max_length=20, choices=QR_STYLE_CHOICES, default="SQUARE")

    background_style = models.CharField(
        max_length=20,
        choices=BACKGROUND_STYLE_CHOICES,
        default="GRADIENT",
    )

    card_bg_color = models.CharField(max_length=20, default="#ffffff")
    card_gradient_start = models.CharField(max_length=20, default="#ffffff")
    card_gradient_end = models.CharField(max_length=20, default="#eff6ff")
    card_border_color = models.CharField(max_length=20, default="#e5e7eb")

    card_text_color = models.CharField(max_length=20, default="#111827")
    heading_color = models.CharField(max_length=20, default="#111827")
    price_color = models.CharField(max_length=20, default="#2563eb")
    muted_text_color = models.CharField(max_length=20, default="#64748b")

    button_color = models.CharField(max_length=20, default="#2563eb")
    button_text_color = models.CharField(max_length=20, default="#ffffff")

    card_radius = models.PositiveIntegerField(default=30)

    landing_font_family = models.CharField(
        max_length=50,
        choices=LANDING_FONT_CHOICES,
        default="Inter",
    )

    landing_gradient_direction = models.CharField(
        max_length=30,
        choices=LANDING_GRADIENT_DIRECTION_CHOICES,
        default="135deg",
    )

    landing_heading_font_size = models.PositiveIntegerField(default=38)
    landing_body_font_size = models.PositiveIntegerField(default=16)
    landing_button_font_size = models.PositiveIntegerField(default=15)
    landing_overlay_font_size = models.PositiveIntegerField(default=42)
    landing_loader_image_size = models.PositiveIntegerField(default=120)

    scans = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} - {self.user.username}"

    def generate_qr_image(self, target_url):
        def safe_rgb(value, default="#111827"):
            try:
                return ImageColor.getrgb(value or default)
            except Exception:
                return ImageColor.getrgb(default)

        def contrast_ratio(c1, c2):
            def luminance(color):
                values = []

                for channel in color[:3]:
                    channel = channel / 255

                    if channel <= 0.03928:
                        values.append(channel / 12.92)
                    else:
                        values.append(((channel + 0.055) / 1.055) ** 2.4)

                return 0.2126 * values[0] + 0.7152 * values[1] + 0.0722 * values[2]

            l1 = luminance(c1)
            l2 = luminance(c2)

            lighter = max(l1, l2)
            darker = min(l1, l2)

            return (lighter + 0.05) / (darker + 0.05)

        def get_font(size=28, bold=False):
            bold_paths = [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "C:/Windows/Fonts/arialbd.ttf",
                "arialbd.ttf",
            ]

            regular_paths = [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "C:/Windows/Fonts/arial.ttf",
                "arial.ttf",
            ]

            paths = bold_paths + regular_paths if bold else regular_paths + bold_paths

            for path in paths:
                try:
                    return ImageFont.truetype(path, size)
                except Exception:
                    continue

            return ImageFont.load_default()

        def get_fontawesome_font(font_type, size):
            if font_type == "brands":
                font_path = finders.find("fontawesomefree/webfonts/fa-brands-400.ttf")
            else:
                font_path = finders.find("fontawesomefree/webfonts/fa-solid-900.ttf")

            if font_path:
                try:
                    return ImageFont.truetype(font_path, size)
                except Exception:
                    return None

            return None

        def text_size(draw, text, font):
            try:
                bbox = draw.textbbox((0, 0), text, font=font)
                return bbox[2] - bbox[0], bbox[3] - bbox[1]
            except Exception:
                return draw.textsize(text, font=font)

        qr_fg = safe_rgb(self.qr_foreground_color, "#111827")
        selected_qr_bg = safe_rgb(self.qr_background_color, "#ffffff")

        def is_dark_color(color):
            r, g, b = color[:3]
            brightness = (r * 299 + g * 587 + b * 114) / 1000
            return brightness < 180

        if is_dark_color(selected_qr_bg):
            qr_bg = safe_rgb("#ffffff")
        else:
            qr_bg = selected_qr_bg

        if contrast_ratio(qr_fg, qr_bg) < 3.8:
            qr_fg = safe_rgb("#111827")
            qr_bg = safe_rgb("#ffffff")

        frame_color = safe_rgb(self.qr_frame_color, "#000000")
        frame_text_color = safe_rgb(self.qr_frame_text_color, "#ffffff")
        frame_bg_color = safe_rgb(self.qr_frame_background_color, "#ffffff")

        eye_border_color = safe_rgb("#111827")
        eye_center_color = safe_rgb("#111827")

        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=13,
            border=4,
        )
        qr.add_data(target_url)
        qr.make(fit=True)

        matrix = qr.get_matrix()
        count = len(matrix)
        box_size = 13
        qr_size = count * box_size

        qr_img = Image.new("RGBA", (qr_size, qr_size), qr_bg + (255,))
        draw = ImageDraw.Draw(qr_img)

        shape = self.qr_shape_style or self.qr_style or "SQUARE"

        def in_finder_area(x, y):
            top_left = x <= 10 and y <= 10
            top_right = x >= count - 11 and y <= 10
            bottom_left = x <= 10 and y >= count - 11
            return top_left or top_right or bottom_left

        def draw_module(x, y, color):
            left = x * box_size
            top = y * box_size
            right = left + box_size
            bottom = top + box_size
            pad = 1

            if shape == "ROUNDED":
                draw.rounded_rectangle(
                    [left + pad, top + pad, right - pad, bottom - pad],
                    radius=4,
                    fill=color + (255,),
                )
            elif shape in ["CIRCLE", "DOTS"]:
                draw.ellipse(
                    [left + pad, top + pad, right - pad, bottom - pad],
                    fill=color + (255,),
                )
            elif shape == "DIAMOND":
                draw.polygon(
                    [
                        (left + box_size / 2, top + pad),
                        (right - pad, top + box_size / 2),
                        (left + box_size / 2, bottom - pad),
                        (left + pad, top + box_size / 2),
                    ],
                    fill=color + (255,),
                )
            else:
                draw.rectangle(
                    [left, top, right, bottom],
                    fill=color + (255,),
                )

        for y in range(count):
            for x in range(count):
                if matrix[y][x] and not in_finder_area(x, y):
                    draw_module(x, y, qr_fg)

        eye_positions = [
            (4, 4),
            (count - 11, 4),
            (4, count - 11),
        ]

        for ex, ey in eye_positions:
            x1 = ex * box_size
            y1 = ey * box_size
            x2 = x1 + 7 * box_size
            y2 = y1 + 7 * box_size

            draw.rounded_rectangle(
                [x1, y1, x2, y2],
                radius=12,
                fill=eye_border_color + (255,),
            )

            inner_gap = box_size
            draw.rounded_rectangle(
                [x1 + inner_gap, y1 + inner_gap, x2 - inner_gap, y2 - inner_gap],
                radius=8,
                fill=qr_bg + (255,),
            )

            center_gap = box_size * 2
            draw.rounded_rectangle(
                [x1 + center_gap, y1 + center_gap, x2 - center_gap, y2 - center_gap],
                radius=6,
                fill=eye_center_color + (255,),
            )

        logo_type = self.qr_logo_type or "NONE"

        if logo_type != "NONE":
            logo_size = int(qr_size * 0.16)
            center = qr_size // 2

            logo_x1 = center - logo_size // 2
            logo_y1 = center - logo_size // 2
            logo_x2 = center + logo_size // 2
            logo_y2 = center + logo_size // 2

            draw.rounded_rectangle(
                [logo_x1, logo_y1, logo_x2, logo_y2],
                radius=logo_size // 4,
                fill=(255, 255, 255, 255),
                outline=(226, 232, 240, 255),
                width=4,
            )

            if logo_type == "UPLOAD" and self.qr_logo_upload:
                try:
                    self.qr_logo_upload.open("rb")
                    logo = Image.open(self.qr_logo_upload).convert("RGBA")
                    self.qr_logo_upload.close()

                    resample_filter = getattr(Image, "Resampling", Image).LANCZOS
                    logo.thumbnail((logo_size - 18, logo_size - 18), resample_filter)

                    lx = center - logo.width // 2
                    ly = center - logo.height // 2

                    qr_img.alpha_composite(logo, (lx, ly))
                except Exception:
                    pass
            else:
                icon_map = {
                    "WHATSAPP": {
                        "glyph": "\uf232",
                        "font": "brands",
                        "color": (37, 211, 102, 255),
                        "scale": 0.68,
                        "fallback": "WA",
                    },
                    "LINK": {
                        "glyph": "\uf0c1",
                        "font": "solid",
                        "color": (124, 58, 237, 255),
                        "scale": 0.55,
                        "fallback": "LINK",
                    },
                    "LOCATION": {
                        "glyph": "\uf3c5",
                        "font": "solid",
                        "color": (220, 38, 38, 255),
                        "scale": 0.58,
                        "fallback": "PIN",
                    },
                    "WIFI": {
                        "glyph": "\uf1eb",
                        "font": "solid",
                        "color": (8, 145, 178, 255),
                        "scale": 0.55,
                        "fallback": "WiFi",
                    },
                    "EMAIL": {
                        "glyph": "\uf0e0",
                        "font": "solid",
                        "color": (202, 138, 4, 255),
                        "scale": 0.55,
                        "fallback": "@",
                    },
                    "ID": {
                        "glyph": "\uf2c2",
                        "font": "solid",
                        "color": (37, 99, 235, 255),
                        "scale": 0.55,
                        "fallback": "ID",
                    },
                    "SHOP": {
                        "glyph": "\uf54e",
                        "font": "solid",
                        "color": (22, 163, 74, 255),
                        "scale": 0.55,
                        "fallback": "SHOP",
                    },
                }

                icon_data = icon_map.get(logo_type)

                if icon_data:
                    icon_font_size = int(logo_size * icon_data["scale"])
                    icon_font = get_fontawesome_font(icon_data["font"], icon_font_size)

                    if icon_font:
                        glyph = icon_data["glyph"]
                        bbox = draw.textbbox((0, 0), glyph, font=icon_font)
                        tw = bbox[2] - bbox[0]
                        th = bbox[3] - bbox[1]

                        draw.text(
                            (
                                center - tw / 2 - bbox[0],
                                center - th / 2 - bbox[1],
                            ),
                            glyph,
                            fill=icon_data["color"],
                            font=icon_font,
                        )
                    else:
                        fallback_text = icon_data["fallback"]
                        font_size = logo_size // 3

                        if len(fallback_text) >= 3:
                            font_size = logo_size // 5

                        font = get_font(font_size, bold=True)
                        tw, th = text_size(draw, fallback_text, font)

                        draw.text(
                            (center - tw / 2, center - th / 2 - 2),
                            fallback_text,
                            fill=icon_data["color"],
                            font=font,
                        )

        frame_style = self.qr_frame_style or "SCAN_BOX"
        frame_text = (self.qr_frame_text or "Scan me!").strip() or "Scan me!"

        if frame_style == "NONE":
            final_img = qr_img.convert("RGB")
        else:
            final_w = qr_size + 130
            final_h = qr_size + 190

            if frame_style == "ROUND":
                final_h = qr_size + 215

            final_img = Image.new("RGBA", (final_w, final_h), frame_bg_color + (255,))
            frame_draw = ImageDraw.Draw(final_img)

            qr_x = (final_w - qr_size) // 2
            qr_y = 48
            text_h = 62
            text_y = qr_y + qr_size + 22

            if frame_style == "MAIL":
                frame_draw.rectangle(
                    [qr_x - 26, qr_y - 32, qr_x + qr_size + 26, qr_y + qr_size + 66],
                    fill=frame_bg_color + (255,),
                    outline=frame_color + (255,),
                    width=8,
                )

                frame_draw.line(
                    [
                        (qr_x - 26, qr_y - 32),
                        (final_w // 2, qr_y + 38),
                        (qr_x + qr_size + 26, qr_y - 32),
                    ],
                    fill=frame_color + (255,),
                    width=5,
                )

            elif frame_style == "HAND":
                frame_draw.rounded_rectangle(
                    [qr_x - 28, qr_y - 26, qr_x + qr_size + 28, qr_y + qr_size + 82],
                    radius=26,
                    outline=frame_color + (255,),
                    width=8,
                    fill=frame_bg_color + (255,),
                )

                frame_draw.rounded_rectangle(
                    [qr_x - 68, qr_y + qr_size - 14, qr_x + qr_size + 68, qr_y + qr_size + 44],
                    radius=30,
                    fill=frame_color + (80,),
                )

            elif frame_style == "BADGE":
                frame_draw.rounded_rectangle(
                    [qr_x - 38, qr_y - 38, qr_x + qr_size + 38, qr_y + qr_size + 92],
                    radius=46,
                    fill=frame_color + (255,),
                )

                frame_draw.rounded_rectangle(
                    [qr_x - 12, qr_y - 12, qr_x + qr_size + 12, qr_y + qr_size + 16],
                    radius=24,
                    fill=frame_bg_color + (255,),
                )

            elif frame_style == "TICKET":
                frame_draw.rounded_rectangle(
                    [qr_x - 34, qr_y - 30, qr_x + qr_size + 34, qr_y + qr_size + 86],
                    radius=24,
                    fill=frame_bg_color + (255,),
                    outline=frame_color + (255,),
                    width=8,
                )

                hole_r = 22

                frame_draw.ellipse(
                    [
                        qr_x - 50,
                        qr_y + qr_size // 2 - hole_r,
                        qr_x - 6,
                        qr_y + qr_size // 2 + hole_r,
                    ],
                    fill=frame_bg_color + (255,),
                )

                frame_draw.ellipse(
                    [
                        qr_x + qr_size + 6,
                        qr_y + qr_size // 2 - hole_r,
                        qr_x + qr_size + 50,
                        qr_y + qr_size // 2 + hole_r,
                    ],
                    fill=frame_bg_color + (255,),
                )

            elif frame_style == "ROUND":
                frame_draw.ellipse(
                    [qr_x - 64, qr_y - 48, qr_x + qr_size + 64, qr_y + qr_size + 116],
                    fill=frame_color + (255,),
                )

                frame_draw.rounded_rectangle(
                    [qr_x - 12, qr_y - 12, qr_x + qr_size + 12, qr_y + qr_size + 12],
                    radius=24,
                    fill=frame_bg_color + (255,),
                )

            elif frame_style == "POSTER":
                frame_draw.rounded_rectangle(
                    [qr_x - 28, qr_y - 28, qr_x + qr_size + 28, qr_y + qr_size + 88],
                    radius=14,
                    fill=frame_bg_color + (255,),
                    outline=frame_color + (255,),
                    width=8,
                )

                frame_draw.line(
                    [qr_x - 28, qr_y - 28, qr_x + qr_size + 28, qr_y - 28],
                    fill=frame_color + (255,),
                    width=15,
                )

            else:
                frame_draw.rounded_rectangle(
                    [qr_x - 26, qr_y - 26, qr_x + qr_size + 26, qr_y + qr_size + 84],
                    radius=28,
                    fill=frame_bg_color + (255,),
                    outline=frame_color + (255,),
                    width=8,
                )

            final_img.alpha_composite(qr_img, (qr_x, qr_y))

            font = get_font(34, bold=True)

            while True:
                tw, th = text_size(frame_draw, frame_text, font)

                if tw <= final_w - 100 or font.size <= 16:
                    break

                font = get_font(font.size - 2, bold=True)

            label_w = min(final_w - 70, max(tw + 58, 190))
            label_x = (final_w - label_w) // 2

            if frame_style == "BADGE":
                label_fill = frame_bg_color
                label_text_fill = frame_color
            else:
                label_fill = frame_color
                label_text_fill = frame_text_color

            frame_draw.rounded_rectangle(
                [label_x, text_y, label_x + label_w, text_y + text_h],
                radius=18,
                fill=label_fill + (255,),
            )

            tw, th = text_size(frame_draw, frame_text, font)

            frame_draw.text(
                (final_w // 2 - tw / 2, text_y + text_h // 2 - th / 2 - 2),
                frame_text,
                fill=label_text_fill + (255,),
                font=font,
            )

            final_img = final_img.convert("RGB")

        buffer = BytesIO()
        final_img.save(buffer, format="PNG", optimize=True)

        filename = f"qr_{self.slug}.png"
        self.qr_image.save(filename, ContentFile(buffer.getvalue()), save=False)
        self.save(update_fields=["qr_image", "updated_at"])


class QRScan(models.Model):
    qr = models.ForeignKey(
        QRCode,
        on_delete=models.CASCADE,
        related_name="scan_logs",
    )
    scanned_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    referrer = models.URLField(max_length=1000, blank=True)

    class Meta:
        ordering = ["-scanned_at"]

    def __str__(self):
        return f"{self.qr.title} - {self.scanned_at}"


class UserLoginActivity(models.Model):
    LOGIN_METHOD_CHOICES = (
        ("EMAIL", "Email / Password"),
        ("GOOGLE", "Google"),
    )

    DEVICE_CHOICES = (
        ("DESKTOP", "Desktop"),
        ("MOBILE", "Mobile"),
        ("TABLET", "Tablet"),
        ("UNKNOWN", "Unknown"),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="login_activities",
    )
    username = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    full_name = models.CharField(max_length=255, blank=True)

    login_method = models.CharField(
        max_length=20,
        choices=LOGIN_METHOD_CHOICES,
        default="EMAIL",
    )

    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    browser_name = models.CharField(max_length=80, blank=True)
    device_type = models.CharField(
        max_length=20,
        choices=DEVICE_CHOICES,
        default="UNKNOWN",
    )

    login_path = models.CharField(max_length=255, blank=True)
    login_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-login_at"]

    def __str__(self):
        return f"{self.email or self.username} - {self.login_method} - {self.login_at}"


class UserSubscription(models.Model):
    PLAN_CHOICES = (
        ("FREE_TRIAL", "Free Trial"),
        ("MONTHLY", "Monthly"),
        ("YEARLY", "Yearly"),
        ("CUSTOM", "Custom"),
        ("LIFETIME", "Lifetime"),
    )

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="subscription",
    )

    trial_started_at = models.DateTimeField()
    trial_ends_at = models.DateTimeField()

    current_plan = models.CharField(
        max_length=20,
        choices=PLAN_CHOICES,
        default="FREE_TRIAL",
    )

    paid_until = models.DateTimeField(null=True, blank=True)
    is_blocked = models.BooleanField(default=False)

    is_lifetime_access = models.BooleanField(default=False)

    allowed_qr_types = models.JSONField(
        default=default_allowed_qr_types,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def is_trial_active(self):
        if self.is_lifetime_access:
            return True

        return timezone.now() <= self.trial_ends_at

    def is_paid_active(self):
        if self.is_lifetime_access:
            return True

        return self.paid_until and timezone.now() <= self.paid_until

    def has_active_access(self):
        if self.is_blocked:
            return False

        if self.is_lifetime_access:
            return True

        return self.is_trial_active() or self.is_paid_active()

    def access_end_at(self):
        if self.is_lifetime_access:
            return None

        dates = [self.trial_ends_at]

        if self.paid_until:
            dates.append(self.paid_until)

        return max(dates)

    def days_remaining(self):
        if self.is_lifetime_access:
            return 999999

        end_at = self.access_end_at()

        if not end_at:
            return 0

        remaining = end_at - timezone.now()

        if remaining.total_seconds() <= 0:
            return 0

        return remaining.days + 1

    def get_allowed_qr_type_values(self):
        valid_values = [
            choice[0]
            for choice in QRCode.QR_TYPE_CHOICES
        ]

        if not self.allowed_qr_types:
            return valid_values

        return [
            qr_type
            for qr_type in self.allowed_qr_types
            if qr_type in valid_values
        ]

    def can_create_qr_type(self, qr_type):
        return qr_type in self.get_allowed_qr_type_values()

    def __str__(self):
        if self.is_lifetime_access:
            return f"{self.user.username} - Lifetime"

        return f"{self.user.username} - {self.current_plan}"


class SubscriptionSetting(models.Model):
    free_trial_days = models.PositiveIntegerField(default=30)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Subscription Setting"
        verbose_name_plural = "Subscription Settings"

    def __str__(self):
        return f"Free Trial - {self.free_trial_days} days"

    @classmethod
    def get_solo(cls):
        setting, created = cls.objects.get_or_create(
            id=1,
            defaults={"free_trial_days": 30}
        )
        return setting
        

class SubscriptionPayment(models.Model):
    PLAN_CHOICES = (
        ("MONTHLY", "Monthly"),
        ("YEARLY", "Yearly"),
    )

    STATUS_CHOICES = (
        ("CREATED", "Created"),
        ("SUCCESS", "Success"),
        ("FAILED", "Failed"),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="subscription_payments",
    )

    plan = models.CharField(max_length=20, choices=PLAN_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    razorpay_order_id = models.CharField(max_length=120, unique=True)
    razorpay_payment_id = models.CharField(max_length=120, blank=True)
    razorpay_signature = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="CREATED",
    )

    paid_from = models.DateTimeField(null=True, blank=True)
    paid_until = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.plan} - {self.status}"



# Add this in testapp/models.py

from django.contrib.auth.models import User

class ContactQuery(models.Model):
    STATUS_CHOICES = (
        ("NEW", "New"),
        ("CONTACTED", "Contacted"),
        ("CLOSED", "Closed"),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contact_queries"
    )

    name = models.CharField(max_length=120)
    country_code = models.CharField(max_length=10, default="+91")
    mobile_number = models.CharField(max_length=20)
    email = models.EmailField()
    reason = models.TextField()

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="NEW")
    admin_note = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Contact Query"
        verbose_name_plural = "Contact Queries"

    def account_label(self):
        if self.user:
            return self.user.get_full_name() or self.user.username
        return "Guest"

    def __str__(self):
        return f"{self.account_label()} - {self.name} - {self.country_code} {self.mobile_number}"



class FeedbackResponse(models.Model):
    qr = models.ForeignKey(
        QRCode,
        on_delete=models.CASCADE,
        related_name="feedback_responses"
    )
    submitted_data = models.JSONField(default=dict, blank=True)
    average_rating = models.FloatField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Feedback Response"
        verbose_name_plural = "Feedback Responses"

    def __str__(self):
        return f"Feedback for {self.qr.title} - {self.created_at.strftime('%d %b %Y %I:%M %p')}"