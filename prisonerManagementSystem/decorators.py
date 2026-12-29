from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

from .permissions import ROLE_GROUPS


def _authorized(user):
    return user.is_authenticated and (
        user.is_superuser or user.groups.filter(name__in=ROLE_GROUPS).exists()
    )


def staff_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not _authorized(request.user):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapped


def permission_required(permission):
    def decorate(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not _authorized(request.user) or not request.user.has_perm(permission):
                raise PermissionDenied
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorate
