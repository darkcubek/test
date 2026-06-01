from rest_framework.permissions import BasePermission


def _user_has_permission(user, resource_name: str, action_name: str) -> bool:
    from apps.access.models import RolePermission, UserRole
    role_ids = UserRole.objects.filter(user=user).values_list('role_id', flat=True)
    return RolePermission.objects.filter(
        role_id__in=role_ids,
        resource__name=resource_name,
        action__name=action_name,
    ).exists()


class HasResourcePermission(BasePermission):
    """
    RBAC permission class. Views must declare:
        resource = 'products'
        action_map = {'GET': 'list', 'POST': 'create', ...}
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        resource = getattr(view, 'resource', None)
        action_map = getattr(view, 'action_map', {
            'GET': 'list',
            'POST': 'create',
            'PUT': 'update',
            'PATCH': 'update',
            'DELETE': 'delete',
        })
        action = action_map.get(request.method)
        if not resource or not action:
            return False

        return _user_has_permission(request.user, resource, action)


class IsAdminRoleUser(BasePermission):
    """Grants access only to users with the 'admin' role."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        from apps.access.models import UserRole
        return UserRole.objects.filter(
            user=request.user,
            role__name='admin',
        ).exists()


def require_permission(resource: str, action: str):
    """Decorator for function-based views."""
    def decorator(view_func):
        def wrapped(request, *args, **kwargs):
            from rest_framework.exceptions import PermissionDenied, NotAuthenticated
            if not request.user or not request.user.is_authenticated:
                raise NotAuthenticated()
            if not _user_has_permission(request.user, resource, action):
                raise PermissionDenied()
            return view_func(request, *args, **kwargs)
        return wrapped
    return decorator
