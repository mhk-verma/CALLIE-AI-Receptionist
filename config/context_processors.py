"""
Context processors for adding common data to templates.
"""
from apps.businesses.models import Business
from apps.subscriptions.models import Subscription, UsageTracking


def business_context(request):
    """
    Add business to context for authenticated users.
    """
    if request.user.is_authenticated:
        business = Business.objects.filter(owner=request.user).first()
        return {'business': business}
    return {}


def subscription_context(request):
    """
    Add subscription info to context for authenticated users.
    """
    if request.user.is_authenticated:
        subscription = Subscription.objects.filter(user=request.user).first()
        usage = None
        if subscription:
            usage = UsageTracking.objects.filter(
                subscription=subscription
            ).order_by('-period_start').first()
        return {
            'subscription': subscription,
            'usage': usage
        }
    return {}
