from io import BytesIO
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError
from rest_framework import serializers

from .models import UserProfile

User = get_user_model()

COMPLETION_FIELDS = [
    ("avatar", "Profile photo", "personal"),
    ("display_name", "Full name", "personal"),
    ("headline", "Headline", "personal"),
    ("bio", "Short bio", "personal"),
    ("city", "City", "location"),
    ("country", "Country", "location"),
    ("education_level", "Education level", "education"),
    ("skills", "Skills", "skills"),
    ("learning_goal", "Learning goal", "skills"),
    ("github", "GitHub or Website", "links"),
]


class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    is_staff = serializers.BooleanField(source="user.is_staff", read_only=True)
    date_joined = serializers.DateTimeField(source="user.date_joined", read_only=True)
    last_login = serializers.DateTimeField(source="user.last_login", read_only=True)
    avatar_url = serializers.SerializerMethodField()
    profile_completion = serializers.SerializerMethodField()
    missing_fields = serializers.SerializerMethodField()
    initials = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = (
            "id",
            "username",
            "email",
            "is_staff",
            "date_joined",
            "last_login",
            "avatar",
            "avatar_url",
            "initials",
            "display_name",
            "headline",
            "role",
            "bio",
            "phone",
            "date_of_birth",
            "gender",
            "city",
            "country",
            "education_level",
            "institution",
            "field_of_study",
            "skills",
            "interests",
            "learning_goal",
            "learning_pace",
            "profile_visibility",
            "website",
            "github",
            "linkedin",
            "is_public_profile",
            "email_notifications",
            "profile_completion",
            "missing_fields",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "username",
            "email",
            "is_staff",
            "date_joined",
            "last_login",
            "role",
            "avatar_url",
            "profile_completion",
            "missing_fields",
            "initials",
            "created_at",
            "updated_at",
        )

    def get_avatar_url(self, obj):
        if not obj.avatar:
            return None
        request = self.context.get("request")
        url = obj.avatar.url
        return request.build_absolute_uri(url) if request else url

    def get_initials(self, obj):
        name = (obj.display_name or obj.user.username or "CS").strip()
        parts = [p[0] for p in name.split() if p]
        return ("".join(parts)[:2] or "CS").upper()

    def _missing_items(self, obj):
        missing = []
        for field_name, label, section in COMPLETION_FIELDS:
            if field_name == "github":
                has_link = bool(obj.github or obj.website or obj.linkedin)
                if not has_link:
                    missing.append({"field": "github", "label": label, "section": section})
                continue
            val = getattr(obj, field_name, None)
            if not val:
                missing.append({"field": field_name, "label": label, "section": section})
        return missing

    def get_missing_fields(self, obj):
        return self._missing_items(obj)

    def get_profile_completion(self, obj):
        total = len(COMPLETION_FIELDS)
        missing = len(self._missing_items(obj))
        return round(((total - missing) / total) * 100)

    def validate_skills(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Skills must be a list of tags.")
        cleaned = [str(item).strip() for item in value if str(item).strip()]
        if len(cleaned) > 15:
            raise serializers.ValidationError("Maximum 15 skills allowed.")
        return cleaned

    def validate_interests(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Interests must be a list of tags.")
        cleaned = [str(item).strip() for item in value if str(item).strip()]
        if len(cleaned) > 15:
            raise serializers.ValidationError("Maximum 15 interests allowed.")
        return cleaned

    def validate_date_of_birth(self, value):
        from django.utils import timezone

        if value and value > timezone.localdate():
            raise serializers.ValidationError("Date of birth cannot be in the future.")
        return value

    def update(self, instance, validated_data):
        if "profile_visibility" in validated_data and "is_public_profile" not in validated_data:
            validated_data["is_public_profile"] = validated_data["profile_visibility"] == "public"
        elif "is_public_profile" in validated_data and "profile_visibility" not in validated_data:
            validated_data["profile_visibility"] = (
                "public" if validated_data["is_public_profile"] else "private"
            )
        return super().update(instance, validated_data)


class AvatarUploadSerializer(serializers.Serializer):
    avatar = serializers.ImageField()

    def validate_avatar(self, file_obj):
        max_bytes = 2 * 1024 * 1024
        if file_obj.size > max_bytes:
            raise serializers.ValidationError("Image must be 2 MB or smaller.")

        try:
            file_obj.seek(0)
            img = Image.open(file_obj)
            img.verify()
            file_obj.seek(0)
            img = Image.open(file_obj)
        except (UnidentifiedImageError, Exception):
            raise serializers.ValidationError("Invalid image file. Upload JPG, PNG, or WebP.")

        if img.format not in ("JPEG", "PNG", "WEBP"):
            raise serializers.ValidationError("Only JPG, PNG, or WebP images are supported.")

        width, height = img.size
        if width < 200 or height < 200:
            raise serializers.ValidationError("Image must be at least 200x200 pixels.")

        # Normalize orientation, center-crop & resize to 512x512, strip EXIF
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")
        img = ImageOps.fit(img, (512, 512), method=Image.Resampling.LANCZOS)

        buf = BytesIO()
        ext = "webp" if img.format == "WEBP" else ("png" if img.mode == "RGBA" else "jpg")
        pil_fmt = "WEBP" if ext == "webp" else ("PNG" if ext == "png" else "JPEG")
        if pil_fmt == "JPEG" and img.mode == "RGBA":
            img = img.convert("RGB")
        img.save(buf, format=pil_fmt, quality=88)
        buf.seek(0)

        filename = f"{uuid.uuid4().hex}.{ext}"
        return ContentFile(buf.read(), name=filename)


class ChangeEmailSerializer(serializers.Serializer):
    new_email = serializers.EmailField()
    current_password = serializers.CharField(write_only=True)

    def validate_new_email(self, value):
        normalized = value.strip().lower()
        user = self.context["request"].user
        if User.objects.filter(email__iexact=normalized).exclude(pk=user.pk).exists():
            raise serializers.ValidationError("This email is already in use.")
        return normalized

    def validate_current_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(min_length=3, max_length=30)
    email = serializers.EmailField(max_length=100)
    display_name = serializers.CharField(max_length=60, required=False, allow_blank=True, default="")
    password = serializers.CharField(min_length=8, max_length=64, write_only=True)
    password2 = serializers.CharField(min_length=8, max_length=64, write_only=True)
    accept_terms = serializers.BooleanField()

    def validate_display_name(self, value):
        cleaned = value.strip()
        if any(ch.isdigit() for ch in cleaned):
            raise serializers.ValidationError("Full name cannot contain digits.")
        return cleaned

    def validate_username(self, value):
        cleaned = value.strip()
        if any(ch.isdigit() for ch in cleaned):
            raise serializers.ValidationError("Username cannot contain digits.")
        if User.objects.filter(username__iexact=cleaned).exists():
            raise serializers.ValidationError("This username is already taken.")
        return cleaned

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def validate_accept_terms(self, value):
        if not value:
            raise serializers.ValidationError("You must accept the Terms of Use and Privacy Policy.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "Passwords do not match."})
        validate_password(attrs["password"])
        return attrs

    def create(self, validated_data):
        username = validated_data["username"]
        email = validated_data["email"]
        display_name = validated_data.get("display_name", "").strip() or username
        password = validated_data["password"]

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            is_staff=False,
            is_superuser=False,
        )
        UserProfile.objects.create(
            user=user,
            display_name=display_name,
            role="learner",
        )
        return user


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        return value.strip().lower()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    new_password2 = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError({"current_password": "Current password is incorrect."})
        if attrs["new_password"] != attrs["new_password2"]:
            raise serializers.ValidationError({"new_password2": "New passwords do not match."})
        validate_password(attrs["new_password"], user=user)
        return attrs


class DeleteAccountSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True)

    def validate_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Incorrect password.")
        return value


from django.core.cache import cache
from rest_framework.exceptions import AuthenticationFailed, Throttled
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer


def resolve_user_by_identifier(identifier: str):
    ident = (identifier or "").strip()
    if not ident:
        return None
    if "@" in ident:
        user = User.objects.filter(email__iexact=ident).first()
        if user:
            return user
        return User.objects.filter(username__iexact=ident).first()
    user = User.objects.filter(username__iexact=ident).first()
    if user:
        return user
    return User.objects.filter(email__iexact=ident).first()


class IdentifierTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Accept username OR email (case-insensitive) in the 'username' field."""

    def validate(self, attrs):
        raw_ident = (attrs.get(self.username_field) or "").strip()
        password = attrs.get("password") or ""
        request = self.context.get("request")
        ip = request.META.get("REMOTE_ADDR", "anon") if request else "anon"
        fail_key = f"login_fail:{ip}:{raw_ident.lower()}"

        failures = cache.get(fail_key, 0)
        if failures >= 5:
            raise Throttled(detail="Too many failed login attempts. Try again in 15 minutes.", wait=900)

        user = resolve_user_by_identifier(raw_ident)
        if user is None or not user.check_password(password):
            cache.set(fail_key, failures + 1, 900)
            raise AuthenticationFailed("Invalid credentials")

        if not user.is_active:
            raise AuthenticationFailed("This account is inactive.")

        cache.delete(fail_key)
        refresh = self.get_token(user)
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }


class OTPRequestSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=150)

    def validate_identifier(self, value):
        return value.strip()


class OTPVerifySerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=150)
    otp = serializers.CharField(min_length=6, max_length=6)

    def validate_identifier(self, value):
        return value.strip()

    def validate_otp(self, value):
        v = value.strip()
        if not v.isdigit():
            raise serializers.ValidationError("Code must be 6 digits.")
        return v


class OTPConfirmSerializer(serializers.Serializer):
    reset_token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)
    new_password2 = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password2"]:
            raise serializers.ValidationError({"new_password2": "Passwords do not match."})
        validate_password(attrs["new_password"])
        return attrs
