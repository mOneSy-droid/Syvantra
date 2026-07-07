from rest_framework.throttling import AnonRateThrottle


class RegisterRateThrottle(AnonRateThrottle):
    """Stricter throttle for the registration endpoint (5/hour/IP per spec
    §Bosqich 3) — separate scope from the general anon rate."""

    scope = "register"
