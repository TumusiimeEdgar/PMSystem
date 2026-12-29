from django.core.exceptions import ImproperlyConfigured

from prisonerManagementSystem.models import Prison
from prisonerManagementSystem.signals import reset_current_user, set_current_user


class PrisonScopeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.prison = None
        if request.user.is_authenticated:
            request.prison = Prison.objects.filter(is_default=True).first()
            if request.prison is None:
                raise ImproperlyConfigured(
                    "No default prison is configured; run migrations and configure the station."
                )
        return self.get_response(request)


class CurrentUserMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and not getattr(user, "is_authenticated", False):
            user = None
        user_token = set_current_user(user)
        try:
            response = self.get_response(request)
        finally:
            reset_current_user(user_token)
        return response
