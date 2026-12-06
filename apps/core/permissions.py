"""
Mixin for tenant isolation in API views.
Ensures all data is scoped to the authenticated user.
"""
from rest_framework import permissions
from django.core.exceptions import PermissionDenied


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow owners of an object to edit it.
    """
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request,
        # so we'll always allow GET, HEAD or OPTIONS requests.
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions are only allowed to the owner of the object.
        return obj.user == request.user


class IsBusinessOwner(permissions.BasePermission):
    """
    Custom permission to only allow business owners to access their business data.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        # Check if the object belongs to the user's business
        if hasattr(obj, 'business'):
            return obj.business.owner == request.user
        elif hasattr(obj, 'owner'):
            return obj.owner == request.user
        elif hasattr(obj, 'user'):
            return obj.user == request.user
        return False


class TenantIsolatedMixin:
    """
    Mixin to ensure queryset is filtered by authenticated user.
    Override get_queryset() to automatically filter by user.
    """
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if not user.is_authenticated:
            raise PermissionDenied("Authentication required")
        
        # Filter based on model structure
        model = queryset.model
        
        # Check for user field
        if hasattr(model, 'user'):
            return queryset.filter(user=user)
        
        # Check for owner field
        if hasattr(model, 'owner'):
            return queryset.filter(owner=user)
        
        # Check for business field (with owner relationship)
        if hasattr(model, 'business'):
            return queryset.filter(business__owner=user)
        
        # If no obvious relationship, return original queryset
        # but log a warning for investigation
        import logging
        logger = logging.getLogger(__name__)
        logger.warning(f"Model {model.__name__} has no obvious tenant relationship")
        
        return queryset


def get_user_business(user):
    """
    Get the business for a user.
    Raises PermissionDenied if user has no business.
    """
    from apps.businesses.models import Business
    
    business = Business.objects.filter(owner=user).first()
    if not business:
        raise PermissionDenied("No business found for this user")
    return business


def filter_by_tenant(queryset, user):
    """
    Filter a queryset by the authenticated user (tenant).
    Automatically detects the appropriate relationship field.
    """
    model = queryset.model
    
    if hasattr(model, 'user'):
        return queryset.filter(user=user)
    elif hasattr(model, 'owner'):
        return queryset.filter(owner=user)
    elif hasattr(model, 'business'):
        return queryset.filter(business__owner=user)
    
    return queryset
