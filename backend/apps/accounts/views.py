from datetime import timedelta
import hashlib
import hmac
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.cache import cache
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import parsers, permissions, response, status, views, viewsets
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import PasswordResetOTP, UserProfile
from .serializers import (
    AvatarUploadSerializer,
    ChangeEmailSerializer,
    ChangePasswordSerializer,
    DeleteAccountSerializer,
    IdentifierTokenObtainPairSerializer,
    OTPConfirmSerializer,
    OTPRequestSerializer,
    OTPVerifySerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UserProfileSerializer,
    resolve_user_by_identifier,
)
from .throttles import (
    AvailabilityRateThrottle,
    AvatarUploadRateThrottle,
    LoginRateThrottle,
    OTPRequestRateThrottle,
    OTPVerifyRateThrottle,
    PasswordResetRateThrottle,
    RegisterRateThrottle,
)


def _log_profile_activity(request, summary):
    try:
        from apps.web_admin.models import ActivityLog

        ActivityLog.objects.create(
            actor=request.user,
            action="profile.updated",
            target_type="UserProfile",
            target_id=str(request.user.pk),
            summary=summary,
            ip=request.META.get("REMOTE_ADDR"),
        )
    except Exception:
        pass

User = get_user_model()


# ---------------------------------------------------------------------------
# Template Views (User Panel & Auth Pages)
# ---------------------------------------------------------------------------

def panel_dashboard_view(request):
    return render(request, "panel/dashboard.html", {"active_nav": "panel"})


def panel_profile_view(request):
    return render(request, "panel/profile.html", {"active_nav": "panel"})


def register_page_view(request):
    return render(request, "accounts/register.html", {"active_nav": "register"})


def forgot_password_page_view(request):
    return render(request, "accounts/forgot_password.html", {"active_nav": "login"})


def reset_password_page_view(request, uidb64, token):
    return redirect("forgot_password")


def welcome_page_view(request):
    return render(request, "accounts/welcome.html", {"active_nav": "panel"})


def verify_email_page_view(request, token):
    verified = False
    try:
        user_id = signing.loads(token, salt="email-verify", max_age=86400)
        user = User.objects.filter(pk=user_id).first()
        if user:
            user.is_active = True
            user.save(update_fields=["is_active"])
            verified = True
    except signing.BadSignature:
        verified = False
    return render(
        request,
        "accounts/verify_email.html",
        {"active_nav": "login", "verified": verified},
    )


# ---------------------------------------------------------------------------
# DRF Auth & Account APIs
# ---------------------------------------------------------------------------

class RegisterView(views.APIView):
    """Public learner registration endpoint."""

    permission_classes = (permissions.AllowAny,)
    throttle_classes = (RegisterRateThrottle,)

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        if getattr(settings, "EMAIL_VERIFICATION", False):
            user.is_active = False
            user.save(update_fields=["is_active"])
            token = signing.dumps(user.pk, salt="email-verify")
            verify_url = request.build_absolute_uri(f"/verify-email/{token}/")
            send_mail(
                "Verify your CompSciTrail email",
                f"Verify your email: {verify_url}",
                "noreply@compscitrail.org",
                [user.email],
                fail_silently=True,
            )
            return response.Response(
                {"detail": "Check your email to verify your account."},
                status=status.HTTP_201_CREATED,
            )

        refresh = RefreshToken.for_user(user)
        return response.Response(
            {
                "user": {
                    "id": user.pk,
                    "username": user.username,
                    "email": user.email,
                    "display_name": user.profile.display_name,
                    "role": user.profile.role,
                    "is_staff": user.is_staff,
                },
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


class CheckUsernameView(views.APIView):
    permission_classes = (permissions.AllowAny,)
    throttle_classes = (AvailabilityRateThrottle,)

    def get(self, request):
        username = request.query_params.get("u", "").strip()
        if not username:
            return response.Response({"available": False})
        exists = User.objects.filter(username__iexact=username).exists()
        return response.Response({"available": not exists})


class CheckEmailView(views.APIView):
    permission_classes = (permissions.AllowAny,)
    throttle_classes = (AvailabilityRateThrottle,)

    def get(self, request):
        email = request.query_params.get("e", "").strip().lower()
        if not email:
            return response.Response({"available": False})
        exists = User.objects.filter(email__iexact=email).exists()
        return response.Response({"available": not exists})


class PasswordResetRequestView(views.APIView):
    permission_classes = (permissions.AllowAny,)
    throttle_classes = (PasswordResetRateThrottle,)

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = request.build_absolute_uri(f"/reset-password/{uid}/{token}/")
            send_mail(
                "Reset your CompSciTrail password",
                f"Use this link to reset your password: {reset_url}",
                "noreply@compscitrail.org",
                [user.email],
                fail_silently=True,
            )
        return response.Response(
            {"detail": "If that email exists, a link is on its way."},
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(views.APIView):
    permission_classes = (permissions.AllowAny,)
    throttle_classes = (PasswordResetRateThrottle,)

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            uid = force_str(urlsafe_base64_decode(serializer.validated_data["uid"]))
            user = User.objects.get(pk=uid)
        except Exception:
            return response.Response(
                {"detail": "Invalid or expired reset link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not default_token_generator.check_token(user, serializer.validated_data["token"]):
            return response.Response(
                {"detail": "Invalid or expired reset link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        return response.Response({"detail": "Password has been reset."})


class ChangePasswordView(views.APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        return response.Response({"detail": "Password updated."})


class DeleteAccountView(views.APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        serializer = DeleteAccountSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.delete()
        return response.Response(status=status.HTTP_204_NO_CONTENT)


class AccountMeView(views.APIView):
    """Return or update the authenticated user's profile."""

    permission_classes = (permissions.IsAuthenticated,)
    parser_classes = (parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser)

    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(
            user=request.user, defaults={"role": "learner"}
        )
        serializer = UserProfileSerializer(profile, context={"request": request})
        return response.Response(serializer.data)

    def patch(self, request):
        profile, _ = UserProfile.objects.get_or_create(
            user=request.user, defaults={"role": "learner"}
        )
        serializer = UserProfileSerializer(
            profile, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        _log_profile_activity(request, f"{request.user.username} updated profile details")
        return response.Response(serializer.data)

    def put(self, request):
        return self.patch(request)


class AvatarUploadView(views.APIView):
    """Upload, replace, or remove the authenticated user's avatar."""

    permission_classes = (permissions.IsAuthenticated,)
    throttle_classes = (AvatarUploadRateThrottle,)
    parser_classes = (parsers.MultiPartParser, parsers.FormParser)

    def post(self, request):
        profile, _ = UserProfile.objects.get_or_create(
            user=request.user, defaults={"role": "learner"}
        )
        serializer = AvatarUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if profile.avatar:
            profile.avatar.delete(save=False)
        profile.avatar = serializer.validated_data["avatar"]
        profile.save(update_fields=["avatar", "updated_at"])
        _log_profile_activity(request, f"{request.user.username} updated profile photo")

        out = UserProfileSerializer(profile, context={"request": request})
        return response.Response(out.data, status=status.HTTP_200_OK)

    def delete(self, request):
        profile, _ = UserProfile.objects.get_or_create(
            user=request.user, defaults={"role": "learner"}
        )
        if profile.avatar:
            profile.avatar.delete(save=False)
            profile.avatar = None
            profile.save(update_fields=["avatar", "updated_at"])
            _log_profile_activity(request, f"{request.user.username} removed profile photo")

        out = UserProfileSerializer(profile, context={"request": request})
        return response.Response(out.data, status=status.HTTP_200_OK)


class ChangeEmailView(views.APIView):
    """Update authenticated user's email after verifying current password."""

    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        serializer = ChangeEmailSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.email = serializer.validated_data["new_email"]
        request.user.save(update_fields=["email"])
        _log_profile_activity(request, f"{request.user.username} updated email")
        return response.Response({"email": request.user.email})


class UserProfileViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only viewset for User Panel profiles."""

    queryset = UserProfile.objects.select_related("user").all()
    serializer_class = UserProfileSerializer
    permission_classes = (permissions.IsAuthenticated,)



def _hash_otp(user_id: int, code: str) -> str:
    msg = f"{settings.SECRET_KEY}:{user_id}:{code}".encode("utf-8")
    return hashlib.sha256(msg).hexdigest()


class IdentifierTokenObtainPairView(TokenObtainPairView):
    """JWT Login supporting username OR email with rate limiting."""

    serializer_class = IdentifierTokenObtainPairSerializer
    throttle_classes = (LoginRateThrottle,)


class OTPRequestView(views.APIView):
    """Request or resend a 6-digit password reset OTP (console email in dev)."""

    permission_classes = (permissions.AllowAny,)
    throttle_classes = (OTPRequestRateThrottle,)

    def post(self, request):
        serializer = OTPRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ident = serializer.validated_data["identifier"]
        ip = request.META.get("REMOTE_ADDR", "anon")
        cooldown_sec = getattr(settings, "OTP_RESEND_COOLDOWN", 60)
        max_per_hour = getattr(settings, "OTP_MAX_SENDS_PER_HOUR", 5)
        expiry_sec = getattr(settings, "OTP_EXPIRY_SECONDS", 300)

        # Enforce cooldown & hourly cap per identifier+IP without leaking existence
        cd_key = f"otp_cd:{ip}:{ident.lower()}"
        hr_key = f"otp_hr:{ip}:{ident.lower()}"
        if cache.get(cd_key):
            return response.Response(
                {"detail": f"Please wait {cooldown_sec}s before requesting another code.", "retry_after": cooldown_sec},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
                headers={"Retry-After": str(cooldown_sec)},
            )
        hr_count = cache.get(hr_key, 0)
        if hr_count >= max_per_hour:
            return response.Response(
                {"detail": "Too many code requests. Try again later.", "retry_after": 3600},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
                headers={"Retry-After": "3600"},
            )

        cache.set(cd_key, True, cooldown_sec)
        cache.set(hr_key, hr_count + 1, 3600)

        user = resolve_user_by_identifier(ident)
        if user and user.is_active and user.email:
            now = timezone.now()
            # Invalidate older unused OTPs
            PasswordResetOTP.objects.filter(
                user=user, purpose="password_reset", used_at__isnull=True
            ).update(used_at=now)

            code = f"{secrets.randbelow(10 ** 6):06d}"
            PasswordResetOTP.objects.create(
                user=user,
                code_hash=_hash_otp(user.pk, code),
                purpose="password_reset",
                expires_at=now + timedelta(seconds=expiry_sec),
                ip=request.META.get("REMOTE_ADDR"),
            )

            send_mail(
                "Your CompSciTrail Password Reset Code",
                f"Your 6-digit CompSciTrail verification code is: {code}\nThis code expires in 5 minutes.",
                getattr(settings, "DEFAULT_FROM_EMAIL", "CompSciTrail <no-reply@compscitrail.local>"),
                [user.email],
                fail_silently=True,
            )

            if settings.DEBUG:
                print(
                    "\n==================== CompSciTrail OTP ====================\n"
                    f"To: {user.email}   Code: {code}   Expires in: 5 minutes\n"
                    "==========================================================\n"
                )

        return response.Response(
            {"detail": "If an account exists, a code has been sent.", "cooldown": cooldown_sec},
            status=status.HTTP_200_OK,
        )


class OTPVerifyView(views.APIView):
    """Verify the 6-digit OTP using constant-time comparison and return a signed reset_token."""

    permission_classes = (permissions.AllowAny,)
    throttle_classes = (OTPVerifyRateThrottle,)

    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ident = serializer.validated_data["identifier"]
        otp = serializer.validated_data["otp"]
        max_attempts = getattr(settings, "OTP_MAX_ATTEMPTS", 5)

        user = resolve_user_by_identifier(ident)
        if not user or not user.is_active:
            return response.Response({"detail": "Invalid or expired code."}, status=status.HTTP_400_BAD_REQUEST)

        otp_obj = (
            PasswordResetOTP.objects.filter(
                user=user, purpose="password_reset", used_at__isnull=True
            )
            .order_by("-created_at")
            .first()
        )
        if not otp_obj or otp_obj.expires_at <= timezone.now():
            return response.Response({"detail": "Invalid or expired code."}, status=status.HTTP_400_BAD_REQUEST)

        if otp_obj.attempts >= max_attempts:
            return response.Response(
                {"detail": "Too many attempts. Please request a new code."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        expected_hash = _hash_otp(user.pk, otp)
        if not hmac.compare_digest(otp_obj.code_hash, expected_hash):
            otp_obj.attempts += 1
            otp_obj.save(update_fields=["attempts", "updated_at"])
            if otp_obj.attempts >= max_attempts:
                return response.Response(
                    {"detail": "Too many attempts. Please request a new code."},
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                )
            return response.Response({"detail": "Invalid or expired code."}, status=status.HTTP_400_BAD_REQUEST)

        otp_obj.verified_at = timezone.now()
        otp_obj.save(update_fields=["verified_at", "updated_at"])
        reset_token = signing.dumps({"uid": user.pk, "otp_id": otp_obj.pk}, salt="otp-reset")
        return response.Response({"reset_token": reset_token}, status=status.HTTP_200_OK)


class OTPConfirmView(views.APIView):
    """Consume single-use reset_token, update password, log ActivityLog, and send confirmation email."""

    permission_classes = (permissions.AllowAny,)
    throttle_classes = (PasswordResetRateThrottle,)

    def post(self, request):
        serializer = OTPConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        max_age = getattr(settings, "RESET_TOKEN_EXPIRY_SECONDS", 600)

        try:
            payload = signing.loads(
                serializer.validated_data["reset_token"], salt="otp-reset", max_age=max_age
            )
            user = User.objects.get(pk=payload["uid"])
            otp_obj = PasswordResetOTP.objects.get(
                pk=payload["otp_id"], user=user, verified_at__isnull=False, used_at__isnull=True
            )
        except Exception:
            return response.Response(
                {"detail": "Invalid or expired reset session."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        otp_obj.used_at = timezone.now()
        otp_obj.save(update_fields=["used_at", "updated_at"])

        try:
            from apps.web_admin.models import ActivityLog

            ActivityLog.objects.create(
                actor=user,
                action="password.reset",
                target_type="User",
                target_id=str(user.pk),
                summary=f"{user.username} reset password via OTP",
                ip=request.META.get("REMOTE_ADDR"),
            )
        except Exception:
            pass

        if user.email:
            send_mail(
                "Your CompSciTrail password was changed",
                "Your CompSciTrail password was recently reset. If this was not you, contact support immediately.",
                getattr(settings, "DEFAULT_FROM_EMAIL", "CompSciTrail <no-reply@compscitrail.local>"),
                [user.email],
                fail_silently=True,
            )

        return response.Response({"detail": "Password updated successfully."}, status=status.HTTP_200_OK)
