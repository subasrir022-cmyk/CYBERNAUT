
from functools import wraps
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden

from .models import UserProfile


def role_required(*allowed_roles):

    def decorator(view_func):

        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            # Superuser has full access
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)

            try:
                user_role = request.user.profile.role
            except UserProfile.DoesNotExist:
                return HttpResponseForbidden(
                    "Access denied: User role not assigned."
                )

            if user_role not in allowed_roles:
                return HttpResponseForbidden(
                    "You do not have permission to access this page."
                )

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator
