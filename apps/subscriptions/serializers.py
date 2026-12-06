"""
Serializers for subscription and payment models.
"""
from rest_framework import serializers
from .models import Subscription, Payment, UsageTracking


class SubscriptionSerializer(serializers.ModelSerializer):
    """Serializer for Subscription model."""
    
    is_active = serializers.BooleanField(read_only=True)
    has_expired = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Subscription
        fields = [
            'id', 'user', 'plan', 'status', 'price', 'currency',
            'provider', 'provider_subscription_id', 'current_period_start',
            'current_period_end', 'cancelled_at', 'created_at', 'updated_at',
            'is_active', 'has_expired'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'is_active', 'has_expired']


class PaymentSerializer(serializers.ModelSerializer):
    """Serializer for Payment model."""
    
    class Meta:
        model = Payment
        fields = [
            'id', 'user', 'subscription', 'provider', 'provider_payment_id',
            'provider_order_id', 'amount', 'currency', 'status',
            'signature_verified', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class UsageTrackingSerializer(serializers.ModelSerializer):
    """Serializer for UsageTracking model."""
    
    calls_remaining = serializers.IntegerField(read_only=True)
    messages_remaining = serializers.IntegerField(read_only=True)
    ai_requests_remaining = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = UsageTracking
        fields = [
            'id', 'user', 'subscription', 'period_start', 'period_end',
            'calls_used', 'messages_used', 'ai_requests_used',
            'calls_limit', 'messages_limit', 'ai_requests_limit',
            'calls_remaining', 'messages_remaining', 'ai_requests_remaining',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'calls_remaining', 
                         'messages_remaining', 'ai_requests_remaining']
