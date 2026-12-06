"""
API views for subscription and payment management.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.utils import timezone
from datetime import timedelta
from django_ratelimit.decorators import ratelimit
from .models import Subscription, Payment, UsageTracking
from .serializers import SubscriptionSerializer, PaymentSerializer
from services.payments.razorpay_service import get_razorpay_service
import logging

logger = logging.getLogger(__name__)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@ratelimit(key='user', rate='10/h', method='POST')
def create_payment_order(request):
    """
    Create a Razorpay payment order for subscription or renewal.
    
    Request body:
    {
        "plan": "basic"  // optional, defaults to basic
    }
    
    For new subscriptions: Creates a new subscription
    For expired subscriptions: Creates renewal order for existing subscription
    """
    try:
        user = request.user
        plan = request.data.get('plan', 'basic')
        
        # Check if user already has an active subscription
        active_subscription = Subscription.objects.filter(
            user=user,
            status=Subscription.Status.ACTIVE
        ).first()
        
        if active_subscription and active_subscription.is_active():
            return Response({
                'error': 'You already have an active subscription.',
                'subscription': SubscriptionSerializer(active_subscription).data
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get existing subscription for renewal
        existing_subscription = Subscription.objects.filter(user=user).first()
        
        # Get Razorpay service
        razorpay_service = get_razorpay_service()
        
        if not razorpay_service.is_configured():
            return Response({
                'error': 'Payment service is not configured. Please contact support.'
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        
        # Amount in paise (₹50 = 5000 paise)
        amount = 5000  # ₹50
        
        # Create order
        order = razorpay_service.create_order(
            amount=amount,
            currency='INR',
            notes={
                'user_id': str(user.id),
                'user_email': user.email,
                'plan': plan,
                'is_renewal': 'true' if existing_subscription else 'false'
            }
        )
        
        return Response({
            'order_id': order['order_id'],
            'amount': order['amount'],
            'currency': order['currency'],
            'key_id': order['key_id'],
            'user_name': user.get_full_name(),
            'user_email': user.email,
            'user_contact': user.phone or '',
            'is_renewal': existing_subscription is not None,
        })
        
    except Exception as e:
        logger.error(f"Error creating payment order: {e}")
        return Response({
            'error': 'Failed to create payment order. Please try again.'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
@ratelimit(key='ip', rate='100/m', method='POST')
def razorpay_webhook(request):
    """
    Handle Razorpay payment webhook.
    
    This endpoint:
    1. Verifies webhook signature
    2. Checks for idempotency (duplicate webhooks)
    3. Creates/updates payment record
    4. Activates subscription on successful payment
    """
    try:
        # Get webhook payload
        webhook_data = request.data
        
        # Extract signature
        razorpay_signature = request.headers.get('X-Razorpay-Signature')
        if not razorpay_signature:
            logger.warning("Webhook received without signature")
            return Response({'error': 'Missing signature'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Verify signature
        razorpay_service = get_razorpay_service()
        
        # Extract order_id, payment_id from webhook
        # Razorpay sends the signature as: header1|header2
        try:
            signature_parts = razorpay_signature.split('|')
            if len(signature_parts) != 2:
                return Response({'error': 'Invalid signature format'}, status=status.HTTP_400_BAD_REQUEST)
            
            # The actual signature verification needs the order_id and payment_id
            # These are in the webhook payload
            razorpay_order_id = webhook_data.get('payload', {}).get('payment', {}).get('entity', {}).get('order_id')
            razorpay_payment_id = webhook_data.get('payload', {}).get('payment', {}).get('entity', {}).get('id')
            
            if not razorpay_order_id or not razorpay_payment_id:
                logger.error(f"Webhook missing order_id or payment_id: {webhook_data}")
                return Response({'error': 'Invalid webhook payload'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Verify signature
            if not razorpay_service.verify_payment_signature(
                razorpay_order_id,
                razorpay_payment_id,
                signature_parts[1]  # The actual signature
            ):
                logger.warning(f"Invalid webhook signature for payment {razorpay_payment_id}")
                return Response({'error': 'Invalid signature'}, status=status.HTTP_400_BAD_REQUEST)
        
        except Exception as e:
            logger.error(f"Error verifying webhook signature: {e}")
            return Response({'error': 'Signature verification failed'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Check idempotency - has this payment already been processed?
        existing_payment = Payment.objects.filter(
            provider_payment_id=razorpay_payment_id
        ).first()
        
        if existing_payment:
            logger.info(f"Payment {razorpay_payment_id} already processed")
            return Response({'status': 'already_processed'}, status=status.HTTP_200_OK)
        
        # Get payment details from Razorpay
        payment_details = razorpay_service.get_payment_details(razorpay_payment_id)
        
        if not payment_details:
            logger.error(f"Failed to fetch payment details for {razorpay_payment_id}")
            return Response({'error': 'Failed to fetch payment details'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # Get user from order notes
        notes = webhook_data.get('payload', {}).get('payment', {}).get('entity', {}).get('notes', {})
        user_id = notes.get('user_id')
        
        if not user_id:
            logger.error(f"Webhook missing user_id in notes: {notes}")
            return Response({'error': 'Invalid user data'}, status=status.HTTP_400_BAD_REQUEST)
        
        from apps.accounts.models import User
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            logger.error(f"User {user_id} not found")
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Get or create subscription
        subscription = Subscription.objects.filter(user=user).first()
        is_renewal = notes.get('is_renewal', 'false') == 'true'
        
        if not subscription:
            # Create new subscription
            subscription = Subscription.objects.create(
                user=user,
                plan=notes.get('plan', 'basic'),
                status=Subscription.Status.PENDING,
                price=50.00,
                currency='INR',
                provider='razorpay',
                provider_order_id=razorpay_order_id
            )
        elif is_renewal:
            # Renewal - update existing subscription
            logger.info(f"Processing renewal for user {user.email}")
        
        # Create payment record
        payment = Payment.objects.create(
            user=user,
            subscription=subscription,
            provider='razorpay',
            provider_payment_id=razorpay_payment_id,
            provider_order_id=razorpay_order_id,
            amount=payment_details['amount'] / 100,  # Convert from paise to rupees
            currency=payment_details['currency'],
            status=Payment.Status.PENDING
        )
        
        # Process payment based on status
        if payment_details['status'] == 'captured':
            # Payment successful - activate or renew subscription
            payment.mark_success()
            
            # Calculate new period
            from datetime import datetime
            period_start = timezone.now()
            period_end = period_start + timedelta(days=30)
            
            subscription.activate(
                provider_subscription_id=razorpay_order_id,
                period_start=period_start,
                period_end=period_end
            )
            
            # Create or update usage tracking for this period
            UsageTracking.objects.filter(
                subscription=subscription,
                period_end__lt=timezone.now()
            ).update(is_active=False)
            
            UsageTracking.objects.create(
                user=user,
                subscription=subscription,
                period_start=period_start,
                period_end=period_end,
                units_allowed=1000,  # Default monthly limit
                units_used=0
            )
            
            # Send payment success email
            from services.notifications.email_service import get_email_service
            email_service = get_email_service()
            email_service.send_payment_success(user, subscription)
            
            logger.info(f"Subscription activated for user {user.email} until {period_end}")
            
        elif payment_details['status'] in ['failed', 'cancelled']:
            payment.mark_failed()
            subscription.status = Subscription.Status.PENDING
            subscription.save()
            logger.info(f"Payment failed for user {user.email}")
        
        return Response({'status': 'success'}, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error processing webhook: {e}")
        return Response({'error': 'Webhook processing failed'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SubscriptionViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing user's subscription."""
    
    permission_classes = [IsAuthenticated]
    serializer_class = SubscriptionSerializer
    
    def get_queryset(self):
        return Subscription.objects.filter(user=self.request.user)


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing user's payments."""
    
    permission_classes = [IsAuthenticated]
    serializer_class = PaymentSerializer
    
    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user).order_by('-created_at')


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def subscription_status(request):
    """Get current subscription status."""
    try:
        user = request.user
        subscription = Subscription.objects.filter(user=user).first()
        
        if not subscription:
            return Response({
                'has_subscription': False,
                'message': 'No subscription found'
            })
        
        return Response({
            'has_subscription': True,
            'subscription': SubscriptionSerializer(subscription).data,
            'is_active': subscription.is_active(),
            'has_expired': subscription.has_expired()
        })
        
    except Exception as e:
        logger.error(f"Error fetching subscription status: {e}")
        return Response({
            'error': 'Failed to fetch subscription status'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
