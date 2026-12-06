"""
Email service for sending transactional emails.
"""
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class EmailService:
    """Service for sending transactional emails."""
    
    def __init__(self):
        self.backend = settings.EMAIL_BACKEND
        self.from_email = settings.DEFAULT_FROM_EMAIL
    
    def send_email_verification(self, user, verification_url):
        """
        Send email verification email.
        
        Args:
            user: User instance
            verification_url: URL for email verification
        """
        try:
            subject = 'Verify Your Email - CALLIE AI Receptionist'
            
            context = {
                'user': user,
                'verification_url': verification_url,
                'company_name': 'CALLIE AI',
            }
            
            # Plain text email for reliability
            plain_message = f"""
Hi {user.get_full_name()},

Thank you for registering with CALLIE AI Receptionist!

Please verify your email address by clicking the link below:
{verification_url}

This link will expire in 24 hours.

If you did not create an account, please ignore this email.

Best regards,
The CALLIE AI Team
"""
            
            send_mail(
                subject,
                plain_message,
                self.from_email,
                [user.email],
                fail_silently=False,
            )
            
            logger.info(f"Email verification sent to {user.email}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending email verification to {user.email}: {e}")
            return False
    
    def send_password_reset(self, user, reset_url):
        """
        Send password reset email.
        
        Args:
            user: User instance
            reset_url: URL for password reset
        """
        try:
            subject = 'Reset Your Password - CALLIE AI Receptionist'
            
            plain_message = f"""
Hi {user.get_full_name()},

We received a request to reset your password for your CALLIE AI Receptionist account.

Click the link below to reset your password:
{reset_url}

This link will expire in 1 hour.

If you did not request a password reset, please ignore this email.

Best regards,
The CALLIE AI Team
"""
            
            send_mail(
                subject,
                plain_message,
                self.from_email,
                [user.email],
                fail_silently=False,
            )
            
            logger.info(f"Password reset email sent to {user.email}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending password reset to {user.email}: {e}")
            return False
    
    def send_welcome_email(self, user):
        """
        Send welcome email after successful registration.
        
        Args:
            user: User instance
        """
        try:
            subject = 'Welcome to CALLIE AI Receptionist!'
            
            plain_message = f"""
Hi {user.get_full_name()},

Welcome to CALLIE AI Receptionist!

Your account has been created successfully. Your AI receptionist is ready to help you manage customer communications 24/7.

To get started:
1. Log in to your account
2. Complete your business profile
3. Configure your AI receptionist
4. Start receiving calls and messages

If you have any questions, feel free to contact our support team.

Best regards,
The CALLIE AI Team
"""
            
            send_mail(
                subject,
                plain_message,
                self.from_email,
                [user.email],
                fail_silently=False,
            )
            
            logger.info(f"Welcome email sent to {user.email}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending welcome email to {user.email}: {e}")
            return False
    
    def send_payment_success(self, user, subscription):
        """
        Send payment success email.
        
        Args:
            user: User instance
            subscription: Subscription instance
        """
        try:
            subject = 'Payment Successful - CALLIE AI Receptionist'
            
            plain_message = f"""
Hi {user.get_full_name()},

Great news! Your payment has been processed successfully.

Subscription Details:
- Plan: {subscription.get_plan_display()}
- Amount: ₹{subscription.price}
- Valid until: {subscription.current_period_end.strftime('%B %d, %Y')}

Your CALLIE AI receptionist is now active and ready to help your business.

Best regards,
The CALLIE AI Team
"""
            
            send_mail(
                subject,
                plain_message,
                self.from_email,
                [user.email],
                fail_silently=False,
            )
            
            logger.info(f"Payment success email sent to {user.email}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending payment success email to {user.email}: {e}")
            return False
    
    def send_subscription_expired(self, user):
        """
        Send subscription expiration notice.
        
        Args:
            user: User instance
        """
        try:
            subject = 'Subscription Expired - CALLIE AI Receptionist'
            
            plain_message = f"""
Hi {user.get_full_name()},

Your CALLIE AI Receptionist subscription has expired.

To continue using our services, please renew your subscription:
https://callie-ai-receptionist.onrender.com/subscriptions/

If you have any questions, feel free to contact our support team.

Best regards,
The CALLIE AI Team
"""
            
            send_mail(
                subject,
                plain_message,
                self.from_email,
                [user.email],
                fail_silently=False,
            )
            
            logger.info(f"Subscription expired email sent to {user.email}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending subscription expired email to {user.email}: {e}")
            return False


def get_email_service():
    """Factory function to get email service."""
    return EmailService()
