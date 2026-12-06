from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views.generic import TemplateView
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, Q
from apps.subscriptions.models import Subscription, UsageTracking
from apps.businesses.models import Business
from apps.calls.models import Call
from apps.contacts.models import Contact
from apps.conversations.models import Conversation


class DashboardView(TemplateView):
    """Main dashboard view."""
    template_name = 'dashboard/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get subscription info
        subscription = Subscription.objects.filter(user=user).first()
        usage = None
        if subscription:
            usage = UsageTracking.objects.filter(
                subscription=subscription
            ).order_by('-period_start').first()
        
        # Get business info
        business = Business.objects.filter(owner=user).first()
        
        # Get real statistics from database
        today = timezone.now().date()
        this_month = timezone.now().replace(day=1)
        
        # Query actual data
        calls_count = Call.objects.filter(
            business=business,
            created_at__date=today
        ).count() if business else 0
        
        messages_count = Conversation.objects.filter(
            business=business,
            created_at__date=today
        ).count() if business else 0
        
        contacts_count = Contact.objects.filter(
            business=business,
            created_at__gte=this_month
        ).count() if business else 0
        
        # Urgent conversations
        urgent_count = Conversation.objects.filter(
            business=business,
            urgency='high',
            created_at__date=today
        ).count() if business else 0
        
        # AI resolved (conversations that ended without escalation)
        ai_resolved_count = Conversation.objects.filter(
            business=business,
            escalated=False,
            created_at__date=today
        ).count() if business else 0
        
        # Escalated conversations
        escalated_count = Conversation.objects.filter(
            business=business,
            escalated=True,
            created_at__date=today
        ).count() if business else 0
        
        context['stats'] = {
            'calls_today': calls_count,
            'messages_today': messages_count,
            'missed_calls': 0,  # Would need missed call tracking
            'urgent_issues': urgent_count,
            'new_contacts': contacts_count,
            'ai_resolved': ai_resolved_count,
            'escalated': escalated_count,
            'customer_satisfaction': None,  # Would need satisfaction tracking
        }
        
        # Recent activity
        recent_calls = Call.objects.filter(
            business=business
        ).order_by('-created_at')[:5] if business else []
        
        recent_conversations = Conversation.objects.filter(
            business=business
        ).order_by('-created_at')[:5] if business else []
        
        context['recent_activity'] = list(recent_calls) + list(recent_conversations)
        context['recent_activity'].sort(key=lambda x: x.created_at, reverse=True)
        context['recent_activity'] = context['recent_activity'][:10]
        
        context['business'] = business
        context['subscription'] = subscription
        context['usage'] = usage
        
        # Add to request for template access
        self.request.business = business
        
        return context
