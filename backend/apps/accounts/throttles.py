from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class RegisterRateThrottle(AnonRateThrottle):
    scope = "register"


class AvailabilityRateThrottle(AnonRateThrottle):
    scope = "auth_check"


class PasswordResetRateThrottle(AnonRateThrottle):
    scope = "password_reset"


class AvatarUploadRateThrottle(UserRateThrottle):
    scope = "avatar_upload"


class LoginRateThrottle(AnonRateThrottle):
    scope = "login"


class OTPRequestRateThrottle(AnonRateThrottle):
    scope = "otp_request"


class OTPVerifyRateThrottle(AnonRateThrottle):
    scope = "otp_verify"
