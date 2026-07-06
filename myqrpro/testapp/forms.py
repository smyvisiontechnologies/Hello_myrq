from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import *


class SignUpForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "Enter your email address",
            "autocomplete": "email",
        })
    )

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def clean_email(self):
        email = self.cleaned_data.get("email", "").lower().strip()

        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("This email is already registered.")

        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"].lower().strip()

        if commit:
            user.save()

        return user


class EmailLoginForm(AuthenticationForm):
    username = forms.EmailField(
        label="Email Address",
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "Enter your email address",
            "autocomplete": "email",
        })
    )

    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Enter your password",
            "autocomplete": "current-password",
        })
    )

    error_messages = {
        "invalid_login": "Please enter a correct email address and password.",
        "inactive": "This account is inactive.",
    }

    def clean(self):
        email = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")

        if email and password:
            try:
                user = User.objects.get(email__iexact=email)
            except User.DoesNotExist:
                raise ValidationError(
                    self.error_messages["invalid_login"],
                    code="invalid_login",
                )

            self.user_cache = authenticate(
                self.request,
                username=user.get_username(),
                password=password,
            )

            if self.user_cache is None:
                raise ValidationError(
                    self.error_messages["invalid_login"],
                    code="invalid_login",
                )

            self.confirm_login_allowed(self.user_cache)

        return self.cleaned_data


class QRCodeForm(forms.ModelForm):
    website_url = forms.URLField(required=False, label="Website Link")

    text_content = forms.CharField(
        required=False,
        label="Text",
        widget=forms.Textarea(attrs={"rows": 5}),
    )

    product_name = forms.CharField(required=False)
    product_brand = forms.CharField(required=False)
    product_price = forms.CharField(required=False)
    product_description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
    )
    product_button_text = forms.CharField(required=False, initial="Contact / Buy Now")
    product_button_link = forms.URLField(required=False)

    event_title = forms.CharField(required=False)
    event_description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    event_latitude = forms.CharField(required=False)
    event_longitude = forms.CharField(required=False)
    google_map_link = forms.URLField(required=False)

    id_name = forms.CharField(required=False)
    id_role = forms.CharField(required=False)
    id_company = forms.CharField(required=False)
    id_phone = forms.CharField(required=False)
    id_email = forms.EmailField(required=False)
    id_address = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    landing_headline = forms.CharField(required=False)
    landing_subheadline = forms.CharField(required=False)

    landing_overlay_text = forms.CharField(required=False)
    landing_overlay_subtext = forms.CharField(required=False)

    landing_description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    landing_paragraph_1 = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    landing_paragraph_2 = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    landing_paragraph_3 = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    landing_cta_text = forms.CharField(required=False, initial="Get Started")
    landing_cta_link = forms.URLField(required=False)

    landing_second_button_text = forms.CharField(required=False, initial="Learn More")
    landing_second_button_link = forms.URLField(required=False)

    landing_feature_1 = forms.CharField(required=False)
    landing_feature_2 = forms.CharField(required=False)
    landing_feature_3 = forms.CharField(required=False)

    landing_extra_caption_1 = forms.CharField(required=False)
    landing_extra_caption_2 = forms.CharField(required=False)
    landing_extra_caption_3 = forms.CharField(required=False)

    coupon_product_name = forms.CharField(required=False)
    coupon_description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
    )
    coupon_code = forms.CharField(required=False)
    coupon_valid_until = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    coupon_button_text = forms.CharField(required=False, initial="Get Coupon")
    coupon_redeem_text = forms.CharField(required=False, initial="Redeem Now")
    coupon_redeem_link = forms.URLField(required=False)
    coupon_display_style = forms.ChoiceField(
        required=False,
        choices=(
            ("FLIP", "Flip Entire Card"),
            ("INLINE", "Show Coupon Inside Same Card"),
        ),
        initial="FLIP",
    )

    landing_loader_animation = forms.ChoiceField(
        required=False,
        choices=(
            ("FADE_UP", "Fade Up"),
            ("ZOOM_IN", "Zoom In"),
            ("SLIDE_LEFT", "Slide Left"),
            ("SLIDE_DOWN", "Slide Down"),
        ),
        initial="FADE_UP",
    )

    landing_scroll_animation = forms.ChoiceField(
        required=False,
        choices=(
            ("FADE_UP", "Fade Up"),
            ("ZOOM_IN", "Zoom In"),
            ("SLIDE_LEFT", "Slide Left"),
            ("SLIDE_RIGHT", "Slide Right"),
        ),
        initial="FADE_UP",
    )
    feedback_title = forms.CharField(required=False, initial="We value your feedback")
    feedback_description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
        initial="Please share your experience with us."
    )
    feedback_submit_text = forms.CharField(required=False, initial="Submit Feedback")
    feedback_success_message = forms.CharField(
        required=False,
        initial="Thank you! Your feedback has been submitted successfully."
    )

    class Meta:
        model = QRCode
        fields = [
            "title",
            "qr_type",

            "uploaded_image",
            "product_image",
            "coupon_image",
            "id_photo",
            "id_signature",

            "landing_logo",
            "landing_hero_image",
            "landing_extra_image_1",
            "landing_extra_image_2",
            "landing_extra_image_3",

            "qr_foreground_color",
            "qr_background_color",
            "qr_style",
            "qr_frame_style",
            "qr_frame_text",
            "qr_frame_color",
            "qr_frame_text_color",
            "qr_frame_background_color",
            "qr_shape_style",
            "qr_eye_border_color",
            "qr_eye_center_color",
            "qr_logo_type",
            "qr_logo_upload",

            "background_style",
            "card_bg_color",
            "card_gradient_start",
            "card_gradient_end",
            "card_border_color",

            "card_text_color",
            "heading_color",
            "price_color",
            "muted_text_color",

            "button_color",
            "button_text_color",
            "card_radius",

            "landing_font_family",
            "landing_gradient_direction",
            "landing_heading_font_size",
            "landing_body_font_size",
            "landing_button_font_size",
            "landing_overlay_font_size",
            "landing_loader_image_size",
        ]

        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "Example: My Product QR",
            }),

            "qr_foreground_color": forms.TextInput(attrs={
                "type": "color",
            }),
            "qr_background_color": forms.TextInput(attrs={
                "type": "color",
            }),

            "qr_frame_style": forms.HiddenInput(),
            "qr_shape_style": forms.HiddenInput(),
            "qr_logo_type": forms.HiddenInput(),

            "qr_frame_text": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Scan me!",
            }),
            "qr_frame_color": forms.TextInput(attrs={
                "type": "color",
                "class": "form-control",
            }),
            "qr_frame_text_color": forms.TextInput(attrs={
                "type": "color",
                "class": "form-control",
            }),
            "qr_frame_background_color": forms.TextInput(attrs={
                "type": "color",
                "class": "form-control",
            }),
            "qr_eye_border_color": forms.TextInput(attrs={
                "type": "color",
                "class": "form-control",
            }),
            "qr_eye_center_color": forms.TextInput(attrs={
                "type": "color",
                "class": "form-control",
            }),
            "qr_logo_upload": forms.ClearableFileInput(attrs={
                "class": "form-control",
            }),

            "card_bg_color": forms.TextInput(attrs={
                "type": "color",
            }),
            "card_gradient_start": forms.TextInput(attrs={
                "type": "color",
            }),
            "card_gradient_end": forms.TextInput(attrs={
                "type": "color",
            }),
            "card_border_color": forms.TextInput(attrs={
                "type": "color",
            }),

            "card_text_color": forms.TextInput(attrs={
                "type": "color",
            }),
            "heading_color": forms.TextInput(attrs={
                "type": "color",
            }),
            "price_color": forms.TextInput(attrs={
                "type": "color",
            }),
            "muted_text_color": forms.TextInput(attrs={
                "type": "color",
            }),

            "button_color": forms.TextInput(attrs={
                "type": "color",
            }),
            "button_text_color": forms.TextInput(attrs={
                "type": "color",
            }),

            "card_radius": forms.NumberInput(attrs={
                "min": "10",
                "max": "70",
            }),

            "landing_heading_font_size": forms.NumberInput(attrs={
                "min": "20",
                "max": "80",
            }),
            "landing_body_font_size": forms.NumberInput(attrs={
                "min": "12",
                "max": "30",
            }),
            "landing_button_font_size": forms.NumberInput(attrs={
                "min": "12",
                "max": "30",
            }),
            "landing_overlay_font_size": forms.NumberInput(attrs={
                "min": "20",
                "max": "90",
            }),
            "landing_loader_image_size": forms.NumberInput(attrs={
                "min": "60",
                "max": "240",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            css = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{css} form-control".strip()

        if "landing_font_family" in self.fields:
            self.fields["landing_font_family"].choices = get_active_landing_font_choices()

        data = self.instance.data if self.instance and self.instance.pk else {}

        initial_map = {
            "website_url": data.get("website_url", ""),
            "text_content": data.get("text_content", ""),

            "product_name": data.get("product_name", ""),
            "product_brand": data.get("product_brand", ""),
            "product_price": data.get("product_price", ""),
            "product_description": data.get("product_description", ""),
            "product_button_text": data.get("product_button_text", "Contact / Buy Now"),
            "product_button_link": data.get("product_button_link", ""),

            "coupon_product_name": data.get("coupon_product_name", ""),
            "coupon_description": data.get("coupon_description", ""),
            "coupon_code": data.get("coupon_code", "SALE25OFF"),
            "coupon_valid_until": data.get("coupon_valid_until", ""),
            "coupon_button_text": data.get("coupon_button_text", "Get Coupon"),
            "coupon_redeem_text": data.get("coupon_redeem_text", "Redeem Now"),
            "coupon_redeem_link": data.get("coupon_redeem_link", ""),
            "coupon_display_style": data.get("coupon_display_style", "FLIP"),

            "event_title": data.get("event_title", ""),
            "event_description": data.get("event_description", ""),
            "event_latitude": data.get("event_latitude", ""),
            "event_longitude": data.get("event_longitude", ""),
            "google_map_link": data.get("google_map_link", ""),

            "id_name": data.get("id_name", ""),
            "id_role": data.get("id_role", ""),
            "id_company": data.get("id_company", ""),
            "id_phone": data.get("id_phone", ""),
            "id_email": data.get("id_email", ""),
            "id_address": data.get("id_address", ""),

            "landing_headline": data.get("landing_headline", ""),
            "landing_subheadline": data.get("landing_subheadline", ""),

            "landing_overlay_text": data.get("landing_overlay_text", ""),
            "landing_overlay_subtext": data.get("landing_overlay_subtext", ""),

            "landing_description": data.get("landing_description", ""),
            "landing_paragraph_1": data.get("landing_paragraph_1", ""),
            "landing_paragraph_2": data.get("landing_paragraph_2", ""),
            "landing_paragraph_3": data.get("landing_paragraph_3", ""),

            "landing_cta_text": data.get("landing_cta_text", "Get Started"),
            "landing_cta_link": data.get("landing_cta_link", ""),

            "landing_second_button_text": data.get("landing_second_button_text", "Learn More"),
            "landing_second_button_link": data.get("landing_second_button_link", ""),

            "landing_feature_1": data.get("landing_feature_1", ""),
            "landing_feature_2": data.get("landing_feature_2", ""),
            "landing_feature_3": data.get("landing_feature_3", ""),

            "landing_extra_caption_1": data.get("landing_extra_caption_1", ""),
            "landing_extra_caption_2": data.get("landing_extra_caption_2", ""),
            "landing_extra_caption_3": data.get("landing_extra_caption_3", ""),

            "landing_loader_animation": data.get("landing_loader_animation", "FADE_UP"),
            "landing_scroll_animation": data.get("landing_scroll_animation", "FADE_UP"),
        }

        for key, value in initial_map.items():
            if key in self.fields:
                self.fields[key].initial = value
            






# Add this in testapp/forms.py
# Also update import: from .models import QRCode, ContactQuery
import re
from django import forms
from .models import ContactQuery


class ContactQueryForm(forms.ModelForm):
    country_code = forms.ChoiceField(
        choices=(
            ("+91", "🇮🇳 India (+91)"),
        ),
        initial="+91",
        widget=forms.Select(attrs={
            "class": "form-control",
        })
    )

    class Meta:
        model = ContactQuery
        fields = ["name", "country_code", "mobile_number", "email", "reason"]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your full name",
                "autocomplete": "name",
            }),
            "mobile_number": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter 10 digit Indian mobile number",
                "autocomplete": "tel",
                "maxlength": "10",
                "inputmode": "numeric",
                "pattern": "[6-9][0-9]{9}",
            }),
            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your email address",
                "autocomplete": "email",
            }),
            "reason": forms.Textarea(attrs={
                "class": "form-control",
                "placeholder": "Tell us your reason or requirement",
                "rows": 5,
            }),
        }

    def clean_mobile_number(self):
        mobile = self.cleaned_data.get("mobile_number", "").strip()
        digits = re.sub(r"\D", "", mobile)

        if len(digits) != 10:
            raise forms.ValidationError("Please enter exactly 10 digits Indian mobile number.")

        if not re.match(r"^[6-9]\d{9}$", digits):
            raise forms.ValidationError("Indian mobile number must start with 6, 7, 8, or 9.")

        return digits
        