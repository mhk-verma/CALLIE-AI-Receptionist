"""
Subscription and Payment models for SaaS functionality.
"""
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from apps.accounts.models import User
import uuid


class Subscription(models.Model):
    """Subscription model for managing user subscriptions."""
    
    class Status(models.TextChoices):
        TRIAL = 'trial', _('Trial')
        ACTIVE = 'active', _('Active')
        EXPIRED = 'expired', _('Expired')
        CANCELLED = 'cancelled', _('Cancelled')
        PENDING = 'pending', _('Pending Payment')
    
    class Plan(models.TextChoices):
        BASIC = 'basic', _('Basic')
        PRO = 'pro', _('Pro')
        ENTERPRISE = 'enterprise', _('Enterprise')
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions')
    plan = models.CharField(max_length=20, choices=Plan.choices, default=Plan.BASIC)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    
    # Pricing
    price = models.DecimalField(max_digits=10, decimal_places=2, default=50.00)
    currency = models.CharField(max_length=3, default='INR')
    
    # Provider information
    provider = models.CharField(max_length=50, default='razorpay')
    provider_customer_id = models.CharField(max_length=255, blank=True, null=True)
    provider_subscription_id = models.CharField(max_length=255, blank=True, null=True, unique=True)
    
    # Billing period
    current_period_start = models.DateTimeField()
    current_period_end = models.DateTimeField()
    cancelled_at = models.DateTimeField(blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Subscription')
        verbose_name_plural = _('Subscriptions')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['provider_subscription_id']),
            models.Index(fields=['current_period_end']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.get_plan_display()} ({self.get_status_display()})"
    
    def is_active(self):
        """Check if subscription is currently active."""
        return (
            self.status == self.Status.ACTIVE and
            self.current_period_end > timezone.now()
        )
    
    def has_expired(self):
        """Check if subscription has expired."""
        return self.current_period_end <= timezone.now()
    
    def activate(self, provider_subscription_id, period_start, period_end):
        """Activate the subscription."""
        self.status = self.Status.ACTIVE
        self.provider_subscription_id = provider_subscription_id
        self.current_period_start = period_start
        self.current_period_end = period_end
        self.cancelled_at = None
        self.save()
    
    def cancel(self, at_period_end=True):
        """Cancel the subscription."""
        if at_period_end:
            self.cancelled_at = timezone.now()
        else:
            self.status = self.Status.CANCELLED
            self.cancelled_at = timezone.now()
        self.save()
    
    def expire(self):
        """Mark subscription as expired."""
        self.status = self.Status.EXPIRED
        self.save()


class Payment(models.Model):
    """Payment model for tracking all payment transactions."""
    
    class Status(models.TextChoices):
        PENDING = 'pending', _('Pending')
        SUCCESS = 'success', _('Success')
        FAILED = 'failed', _('Failed')
        REFUNDED = 'refunded', _('Refunded')
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name='payments', null=True, blank=True)
    
    # Provider information
    provider = models.CharField(max_length=50, default='razorpay')
    provider_payment_id = models.CharField(max_length=255, unique=True)
    provider_order_id = models.CharField(max_length=255, blank=True, null=True)
    
    # Payment details
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    
    # Security
    signature_verified = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Payment')
        verbose_name_plural = _('Payments')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['provider_payment_id']),
            models.Index(fields=['provider_order_id']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Payment {self.provider_payment_id} - {self.get_status_display()}"
    
    def mark_success(self):
        """Mark payment as successful."""
        self.status = self.Status.SUCCESS
        self.signature_verified = True
        self.save()
    
    def mark_failed(self):
        """Mark payment as failed."""
        self.status = self.Status.FAILED
        self.save()


class UsageTracking(models.Model):
    """Usage tracking model for monitoring monthly usage limits."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='usage_tracking')
    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name='usage_tracking')
    
    # Usage period
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    
    # Usage metrics
    calls_used = models.IntegerField(default=0)
    messages_used = models.IntegerField(default=0)
    ai_requests_used = models.IntegerField(default=0)
    
    # Limits
    calls_limit = models.IntegerField(default=100)
    messages_limit = models.IntegerField(default=500)
    ai_requests_limit = models.IntegerField(default=1000)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Usage Tracking')
        verbose_name_plural = _('Usage Tracking')
        ordering = ['-period_start']
        indexes = [
            models.Index(fields=['user', 'period_start']),
            models.Index(fields=['period_end']),
            models.Index(fields=['subscription', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.period_start} to {self.period_end}"
    
    def has_calls_remaining(self):
        """Check if user has calls remaining."""
        return self.calls_used < self.calls_limit
    
    def has_messages_remaining(self):
        """Check if user has messages remaining."""
        return self.messages_used < self.messages_limit
    
    def has_ai_requests_remaining(self):
        """Check if user has AI requests remaining."""
        return self.ai_requests_used < self.ai_requests_limit
    
    def increment_calls(self):
        """Increment call usage."""
        if self.has_calls_remaining():
            self.calls_used += 1
            self.save()
            return True
        return False
    
    def increment_messages(self):
        """Increment message usage."""
        if self.has_messages_remaining():
            self.messages_used += 1
            self.save()
            return True
        return False
    
    def increment_ai_requests(self):
        """Increment AI request usage."""
        if self.has_ai_requests_remaining():
            self.ai_requests_used += 1
            self.save()
            return True
        return False
    
    def get_calls_remaining(self):
        """Get remaining calls."""
        return max(0, self.calls_limit - self.calls_used)
    
    def get_messages_remaining(self):
        """Get remaining messages."""
        return max(0, self.messages_limit - self.messages_used)
    
    def get_ai_requests_remaining(self):
        """Get remaining AI requests."""
        return max(0, self.ai_requests_limit - self.ai_requests_used)
