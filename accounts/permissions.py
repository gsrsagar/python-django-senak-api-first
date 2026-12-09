from rest_framework.permissions import BasePermission

from accounts.models import User


class IsAdminRole(BasePermission):
    """RBAC permission allowing access only to authenticated users with ADMIN role."""

    message = 'Access denied. ADMIN role is required.'

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and user.role == User.Role.ADMIN)
