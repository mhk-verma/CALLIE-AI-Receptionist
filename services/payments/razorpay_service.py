"""
Razorpay payment service for handling payment processing.
"""
import os
import time
import hmac
import hashlib
from typing import Dict, Optional
from django.conf import settings
import logging
import razorpay

logger = logging.getLogger(__name__)


class RazorpayService:
    """Service for Razorpay payment integration."""
    
    def __init__(self):
        self.key_id = os.getenv('RAZORPAY_KEY_ID')
        self.key_secret = os.getenv('RAZORPAY_KEY_SECRET')
        
        if not all([self.key_id, self.key_secret]):
            logger.warning("Razorpay credentials not configured")
        
        self.client = razorpay.Client(auth=(self.key_id, self.key_secret))
    
    def create_order(self, amount: int, currency: str = 'INR', notes: Optional[Dict] = None) -> Dict:
        """
        Create a Razorpay order.
        
        Args:
            amount: Amount in paise (₹50 = 5000 paise)
            currency: Currency code (default INR)
            notes: Additional notes for the order
        
        Returns:
            Dict with order details
        """
        try:
            order_data = {
                'amount': amount,
                'currency': currency,
                'receipt': f'receipt_{notes.get("user_id", "unknown")}_{int(time.time())}',
                'notes': notes or {},
                'payment_capture': 1,
            }
            
            order = self.client.order.create(data=order_data)
            
            return {
                'order_id': order['id'],
                'amount': order['amount'],
                'currency': order['currency'],
                'key_id': self.key_id,
            }
        except Exception as e:
            logger.error(f"Error creating Razorpay order: {e}")
            raise
    
    def verify_payment_signature(self, razorpay_order_id: str, razorpay_payment_id: str, 
                                razorpay_signature: str) -> bool:
        """
        Verify Razorpay payment signature.
        
        Args:
            razorpay_order_id: Order ID from Razorpay
            razorpay_payment_id: Payment ID from Razorpay
            razorpay_signature: Signature from Razorpay
        
        Returns:
            bool: True if signature is valid
        """
        try:
            generated_signature = hmac.sha256(
                self.key_secret.encode('utf-8'),
                f"{razorpay_order_id}|{razorpay_payment_id}".encode('utf-8')
            ).hexdigest()
            
            return hmac.compare_digest(generated_signature, razorpay_signature)
        except Exception as e:
            logger.error(f"Error verifying Razorpay signature: {e}")
            return False
    
    def get_payment_details(self, razorpay_payment_id: str) -> Optional[Dict]:
        """
        Get payment details from Razorpay.
        
        Args:
            razorpay_payment_id: Payment ID from Razorpay
        
        Returns:
            Dict with payment details or None
        """
        try:
            payment = self.client.payment.fetch(razorpay_payment_id)
            return {
                'id': payment['id'],
                'amount': payment['amount'],
                'currency': payment['currency'],
                'status': payment['status'],
                'order_id': payment.get('order_id'),
                'email': payment.get('email'),
                'contact': payment.get('contact'),
                'created_at': payment.get('created_at'),
            }
        except Exception as e:
            logger.error(f"Error fetching Razorpay payment: {e}")
            return None
    
    def is_configured(self) -> bool:
        """Check if Razorpay is properly configured."""
        return bool(self.key_id and self.key_secret)


# Helper function to get service instance
def get_razorpay_service() -> RazorpayService:
    """Factory function to get Razorpay service."""
    return RazorpayService()
