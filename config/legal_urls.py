"""
URL configuration for legal pages.
"""
from django.urls import path
from django.views.generic import TemplateView

urlpatterns = [
    path('privacy/', TemplateView.as_view(template_name='legal/privacy_policy.html'), name='legal:privacy'),
    path('terms/', TemplateView.as_view(template_name='legal/terms_of_service.html'), name='legal:terms'),
    path('refund/', TemplateView.as_view(template_name='legal/refund_policy.html'), name='legal:refund'),
]
