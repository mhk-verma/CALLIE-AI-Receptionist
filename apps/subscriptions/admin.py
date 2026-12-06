from django.contrib import admin
from django.contrib.auth import get_user_model
from .models import Subscription, Payment, UsageTracking

User = get_user_model()


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['user', 'plan', 'status', 'price', 'current_period_start', 'current_period_end', 'created_at']
    list_filter = ['status', 'plan', 'provider', 'created_at']
    search_fields = ['user__email', 'provider_subscription_id']
    readonly_fields = ['created_at', 'updated_at', 'provider_subscription_id', 'provider_customer_id']
    
    def has_add_permission(self, request):
        return request.user.is_superuser
    
    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['user', 'subscription', 'provider_payment_id', 'amount', 'currency', 'status', 'signature_verified', 'created_at']
    list_filter = ['status', 'provider', 'signature_verified', 'created_at']
    search_fields = ['user__email', 'provider_payment_id', 'provider_order_id']
    readonly_fields = ['created_at', 'updated_at', 'provider_payment_id', 'provider_order_id']
    
    def has_add_permission(self, request):
        return request.user.is_superuser
    
    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(UsageTracking)
class UsageTrackingAdmin(admin.ModelAdmin):
    list_display = ['user', 'subscription', 'period_start', 'period_end', 'calls_used', 'messages_used', 'ai_requests_used', 'is_active']
    list_filter = ['period_start', 'period_end', 'is_active']
    search_fields = ['user__email']
    readonly_fields = ['created_at', 'updated_at']
    
    def has_add_permission(self, request):
        return request.user.is_superuser
    
    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
