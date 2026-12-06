"""
Middleware for subscription authorization.
"""
from django.shortcuts import redirect
from django.contrib import messages
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from apps.subscriptions.models import Subscription


class SubscriptionRequiredMixin:
    """
    Mixin for views that require an active subscription.
    """
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in to access this feature.')
            return redirect('accounts:login')
        
        if not request.user.email_verified:
            messages.warning(request, 'Please verify your email address first.')
            return redirect('accounts:verify_email_request')
        
        subscription = Subscription.objects.filter(user=request.user).first()
        
        if not subscription:
            messages.info(request, 'Please subscribe to access this feature.')
            return redirect('subscriptions:pricing')
        
        if subscription.status != Subscription.Status.ACTIVE:
            if subscription.status == Subscription.Status.EXPIRED:
                messages.warning(request, 'Your subscription has expired. Please renew to continue.')
            elif subscription.status == Subscription.Status.CANCELLED:
                messages.warning(request, 'Your subscription has been cancelled.')
            else:
                messages.warning(request, 'Your subscription is not active.')
            return redirect('subscriptions:pricing')
        
        if subscription.current_period_end < timezone.now():
            subscription.status = Subscription.Status.EXPIRED
            subscription.save()
            messages.warning(request, 'Your subscription has expired. Please renew to continue.')
            return redirect('subscriptions:pricing')
        
        return super().dispatch(request, *args, **kwargs)


class VerifiedEmailRequiredMixin:
    """
    Mixin for views that require email verification.
    """
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in to access this feature.')
            return redirect('accounts:login')
        
        if not request.user.email_verified:
            messages.warning(request, 'Please verify your email address first.')
            return redirect('accounts:verify_email_request')
        
        return super().dispatch(request, *args, **kwargs)


def check_subscription(user):
    """
    Check if user has an active subscription.
    
    Args:
        user: User instance
        
    Returns:
        bool: True if user has active subscription, False otherwise
    """
    if not user.is_authenticated or not user.email_verified:
        return False
    
    subscription = Subscription.objects.filter(user=user).first()
    
    if not subscription:
        return False
    
    # Auto-expire if period has ended
    if subscription.current_period_end < timezone.now():
        if subscription.status == Subscription.Status.ACTIVE:
            subscription.status = Subscription.Status.EXPIRED
            subscription.save()
            # Notify user of expiry
            from services.notifications.email_service import get_email_service
            email_service = get_email_service()
            email_service.send_subscription_expired(user)
        return False
    
    if subscription.status != Subscription.Status.ACTIVE:
        return False
    
    return True


def check_usage_available(user):
    """
    Check if user has available usage for this billing period.
    
    Args:
        user: User instance
        
    Returns:
        bool: True if user has available usage, False otherwise
    """
    if not check_subscription(user):
        return False
    
    subscription = Subscription.objects.filter(user=user).first()
    if not subscription:
        return False
    
    from .models import UsageTracking
    usage = UsageTracking.objects.filter(
        subscription=subscription,
        period_start__lte=timezone.now(),
        period_end__gte=timezone.now()
    ).first()
    
    if not usage:
        return True  # No usage tracking yet, allow
    
    if usage.units_used >= usage.units_allowed:
        return False
    
    return True


def consume_usage(user, units=1):
    """
    Consume usage units for a user.
    
    Args:
        user: User instance
        units: Number of units to consume (default: 1)
        
    Returns:
        bool: True if usage was consumed, False if limit reached
    """
    if not check_subscription(user):
        return False
    
    subscription = Subscription.objects.filter(user=user).first()
    if not subscription:
        return False
    
    from .models import UsageTracking
    usage, created = UsageTracking.objects.get_or_create(
        subscription=subscription,
        period_start__lte=timezone.now(),
        period_end__gte=timezone.now(),
        defaults={
            'period_start': subscription.current_period_start,
            'period_end': subscription.current_period_end,
            'units_allowed': 1000,  # Default monthly limit
            'units_used': 0,
        }
    )
    
    if usage.units_used + units > usage.units_allowed:
        return False
    
    usage.units_used += units
    usage.save()
    return True
