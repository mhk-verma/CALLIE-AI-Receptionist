"""
Views for subscription and payment management.
"""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.views.generic import TemplateView
from django.contrib import messages
from .models import Subscription, Payment, UsageTracking


class PricingView(TemplateView):
    """Pricing page view."""
    template_name = 'subscriptions/pricing.html'


@login_required
def subscription_detail(request):
    """View subscription details."""
    try:
        subscription = Subscription.objects.filter(user=request.user).first()
        
        if not subscription:
            return redirect('subscriptions:pricing')
        
        usage_tracking = UsageTracking.objects.filter(
            subscription=subscription
        ).order_by('-period_start').first()
        
        payments = Payment.objects.filter(
            subscription=subscription
        ).order_by('-created_at')[:10]
        
        context = {
            'subscription': subscription,
            'usage_tracking': usage_tracking,
            'payments': payments,
        }
        
        return render(request, 'subscriptions/detail.html', context)
        
    except Exception as e:
        messages.error(request, 'Error loading subscription details.')
        return redirect('dashboard:home')


@login_required
def payment_history(request):
    """View payment history."""
    try:
        payments = Payment.objects.filter(
            user=request.user
        ).order_by('-created_at')
        
        context = {
            'payments': payments,
        }
        
        return render(request, 'subscriptions/payment_history.html', context)
        
    except Exception as e:
        messages.error(request, 'Error loading payment history.')
        return redirect('dashboard:home')
