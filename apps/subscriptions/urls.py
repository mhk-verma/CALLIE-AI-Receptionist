"""
URL configuration for subscriptions app.
"""
from django.urls import path, include
from django.views.generic import TemplateView
from . import api_views, views

app_name = 'subscriptions'

urlpatterns = [
    # Page views
    path('', views.PricingView.as_view(), name='pricing'),
    path('detail/', views.subscription_detail, name='detail'),
    path('payments/', views.payment_history, name='payment_history'),
    
    # API endpoints
    path('api/', include([
        path('create-order/', api_views.create_payment_order, name='create_order'),
        path('webhook/razorpay/', api_views.razorpay_webhook, name='razorpay_webhook'),
        path('status/', api_views.subscription_status, name='status'),
    ])),
    
    # ViewSets
    path('api/subscriptions/', api_views.SubscriptionViewSet.as_view({'get': 'list', 'retrieve': 'retrieve'}), name='subscriptions'),
    path('api/payments/', api_views.PaymentViewSet.as_view({'get': 'list', 'retrieve': 'retrieve'}), name='payments'),
]
