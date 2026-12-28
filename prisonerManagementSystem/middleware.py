from prisonerManagementSystem.signals import set_current_user


class CurrentUserMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and not getattr(user, "is_authenticated", False):
            user = None
        set_current_user(user)
        try:
            response = self.get_response(request)
        finally:
            set_current_user(None)
        return response
