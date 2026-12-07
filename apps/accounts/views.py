from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import CreateView, FormView, TemplateView, UpdateView
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.utils import timezone
from datetime import timedelta
from django_ratelimit.decorators import ratelimit
from django.db import transaction
from .models import User, PasswordReset, EmailVerification
from .forms import SignUpForm, LoginForm, ForgotPasswordForm, ResetPasswordForm, ProfileForm
from services.notifications.email_service import get_email_service
from apps.businesses.models import Business, BusinessHours, ReceptionistConfig, EscalationConfig
import secrets


@method_decorator(ratelimit(key='ip', rate='5/h', method='POST'), name='dispatch')
class SignUpView(CreateView):
    """User registration view."""
    model = User
    form_class = SignUpForm
    template_name = 'accounts/signup.html'
    success_url = reverse_lazy('accounts:login')

    def form_valid(self, form):
        response = super().form_valid(form)
        
        # Create email verification token
        token = secrets.token_urlsafe(32)
        expires_at = timezone.now() + timedelta(hours=24)
        verification = EmailVerification.objects.create(
            user=self.object,
            token=token,
            expires_at=expires_at
        )
        
        # Send verification email
        verification_url = self.request.build_absolute_uri(
            reverse('accounts:verify_email', kwargs={'token': token})
        )
        email_service = get_email_service()
        email_sent = email_service.send_email_verification(self.object, verification_url)
        
        if email_sent:
            messages.success(
                self.request,
                'Account created successfully! Please check your email to verify your account.'
            )
        else:
            messages.warning(
                self.request,
                'Account created but we couldn\'t send the verification email. Please contact support.'
            )
        
        return response


@method_decorator(ratelimit(key='ip', rate='20/h', method='POST'), name='dispatch')
class LoginView(FormView):
    """User login view."""
    form_class = LoginForm
    template_name = 'accounts/login.html'
    success_url = reverse_lazy('dashboard:home')

    def form_valid(self, form):
        user = form.get_user()
        
        # For demo presentation - skip email verification
        # if not user.email_verified:
        #     messages.warning(
        #         self.request,
        #         'Please verify your email address before logging in. Check your inbox for the verification link.'
        #     )
        #     return redirect('accounts:login')
        
        login(self.request, user)
        messages.success(self.request, f'Welcome back, {user.get_full_name()}!')
        
        # Redirect to onboarding if not completed
        if not user.onboarding_completed:
            return redirect('accounts:onboarding')
        
        return super().form_valid(form)


class LogoutView(TemplateView):
    """User logout view."""
    template_name = 'accounts/logout.html'

    def post(self, request, *args, **kwargs):
        logout(request)
        messages.success(request, 'You have been logged out successfully.')
        return redirect('accounts:login')


@method_decorator(ratelimit(key='ip', rate='3/h', method='POST'), name='dispatch')
class ForgotPasswordView(FormView):
    """Forgot password view."""
    form_class = ForgotPasswordForm
    template_name = 'accounts/forgot_password.html'
    success_url = reverse_lazy('accounts:login')

    def form_valid(self, form):
        email = form.cleaned_data['email']
        try:
            user = User.objects.get(email=email)
            
            # Create password reset token
            token = secrets.token_urlsafe(32)
            expires_at = timezone.now() + timedelta(hours=1)
            PasswordReset.objects.create(
                user=user,
                token=token,
                expires_at=expires_at
            )
            
            # Send password reset email
            reset_url = self.request.build_absolute_uri(
                reverse('accounts:reset_password', kwargs={'token': token})
            )
            email_service = get_email_service()
            email_sent = email_service.send_password_reset(user, reset_url)
            
            if email_sent:
                messages.success(
                    self.request,
                    'If an account exists with that email, you will receive password reset instructions.'
                )
            else:
                messages.warning(
                    self.request,
                    'We couldn\'t send the reset email. Please try again or contact support.'
                )
        except User.DoesNotExist:
            messages.success(
                self.request,
                'If an account exists with that email, you will receive password reset instructions.'
            )
        
        return super().form_valid(form)


class ResetPasswordView(FormView):
    """Reset password view."""
    form_class = ResetPasswordForm
    template_name = 'accounts/reset_password.html'
    success_url = reverse_lazy('accounts:login')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['token'] = self.kwargs['token']
        return kwargs

    def form_valid(self, form):
        password_reset = form.password_reset
        password_reset.user.set_password(form.cleaned_data['password'])
        password_reset.user.save()
        password_reset.used = True
        password_reset.save()
        
        messages.success(self.request, 'Your password has been reset successfully.')
        return super().form_valid(form)


class VerifyEmailView(TemplateView):
    """Email verification view."""
    template_name = 'accounts/verify_email.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        token = self.kwargs['token']
        
        try:
            verification = EmailVerification.objects.get(token=token)
            if verification.is_valid():
                verification.user.email_verified = True
                verification.user.save()
                verification.used = True
                verification.save()
                context['success'] = True
                messages.success(self.request, 'Your email has been verified successfully!')
            else:
                context['success'] = False
                context['message'] = 'This verification link has expired or already been used.'
        except EmailVerification.DoesNotExist:
            context['success'] = False
            context['message'] = 'Invalid verification link.'
        
        return context


@method_decorator(login_required, name='dispatch')
class ProfileView(UpdateView):
    """User profile view."""
    model = User
    form_class = ProfileForm
    template_name = 'accounts/profile.html'
    success_url = reverse_lazy('accounts:profile')

    def get_object(self):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, 'Profile updated successfully!')
        return super().form_valid(form)


class OnboardingView(TemplateView):
    """Onboarding wizard view."""
    template_name = 'accounts/onboarding.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['step'] = int(self.request.GET.get('step', 1))
        return context

    def post(self, request, *args, **kwargs):
        step = int(request.POST.get('step', 1))
        
        if step == 1:
            # Business information
            request.session['onboarding_business'] = {
                'name': request.POST.get('business_name'),
                'type': request.POST.get('business_type'),
                'phone': request.POST.get('phone'),
                'email': request.POST.get('email'),
                'address': request.POST.get('address'),
                'website': request.POST.get('website'),
                'description': request.POST.get('description'),
            }
            return redirect(f"{request.path}?step=2")
        
        elif step == 2:
            # Business hours
            request.session['onboarding_hours'] = request.POST.dict()
            return redirect(f"{request.path}?step=3")
        
        elif step == 3:
            # AI receptionist configuration
            request.session['onboarding_receptionist'] = {
                'name': request.POST.get('receptionist_name'),
                'personality': request.POST.get('personality'),
                'greeting': request.POST.get('greeting'),
                'language': request.POST.get('language'),
                'tone': request.POST.get('tone'),
            }
            return redirect(f"{request.path}?step=4")
        
        elif step == 4:
            # FAQs
            request.session['onboarding_faqs'] = request.POST.dict()
            return redirect(f"{request.path}?step=5")
        
        elif step == 5:
            # Escalation settings
            request.session['onboarding_escalation'] = {
                'emergency_contact': request.POST.get('emergency_contact'),
                'owner_email': request.POST.get('owner_email'),
                'urgent_keywords': request.POST.get('urgent_keywords'),
            }
            
            # Create business and complete onboarding
            try:
                with transaction.atomic():
                    # Create business
                    business_data = request.session.get('onboarding_business', {})
                    business = Business.objects.create(
                        owner=request.user,
                        name=business_data.get('business_name', ''),
                        business_type=business_data.get('business_type', ''),
                        phone=business_data.get('phone', ''),
                        email=business_data.get('email', ''),
                        address=business_data.get('address', ''),
                        website=business_data.get('website', ''),
                        description=business_data.get('description', ''),
                        is_active=True,
                    )
                    
                    # Create business hours
                    hours_data = request.session.get('onboarding_hours', {})
                    BusinessHours.objects.create(
                        business=business,
                        monday_open=hours_data.get('monday_open', '09:00'),
                        monday_close=hours_data.get('monday_close', '17:00'),
                        tuesday_open=hours_data.get('tuesday_open', '09:00'),
                        tuesday_close=hours_data.get('tuesday_close', '17:00'),
                        wednesday_open=hours_data.get('wednesday_open', '09:00'),
                        wednesday_close=hours_data.get('wednesday_close', '17:00'),
                        thursday_open=hours_data.get('thursday_open', '09:00'),
                        thursday_close=hours_data.get('thursday_close', '17:00'),
                        friday_open=hours_data.get('friday_open', '09:00'),
                        friday_close=hours_data.get('friday_close', '17:00'),
                        saturday_open=hours_data.get('saturday_open', '09:00'),
                        saturday_close=hours_data.get('saturday_close', '17:00'),
                        sunday_open=hours_data.get('sunday_open', '09:00'),
                        sunday_close=hours_data.get('sunday_close', '17:00'),
                    )
                    
                    # Create receptionist config
                    receptionist_data = request.session.get('onboarding_receptionist', {})
                    ReceptionistConfig.objects.create(
                        business=business,
                        name=receptionist_data.get('receptionist_name', 'Callie'),
                        personality=receptionist_data.get('personality', 'professional'),
                        greeting=receptionist_data.get('greeting', 'Hello! How can I help you today?'),
                        language=receptionist_data.get('language', 'english'),
                        tone=receptionist_data.get('tone', 'friendly'),
                        business_description=business.description,
                    )
                    
                    # Create escalation config
                    escalation_data = request.session.get('onboarding_escalation', {})
                    EscalationConfig.objects.create(
                        business=business,
                        emergency_contact=escalation_data.get('emergency_contact', request.user.phone),
                        owner_email=escalation_data.get('owner_email', request.user.email),
                        urgent_keywords=escalation_data.get('urgent_keywords', 'urgent, emergency, help'),
                    )
                    
                    # Clear session data
                    for key in ['onboarding_business', 'onboarding_hours', 'onboarding_receptionist', 'onboarding_faqs', 'onboarding_escalation']:
                        request.session.pop(key, None)
                    
                    # Mark onboarding as complete
                    request.user.onboarding_completed = True
                    request.user.save()
                    
                    messages.success(request, 'Onboarding completed successfully! Your AI receptionist is now ready.')
                    
            except Exception as e:
                messages.error(request, f'Error completing onboarding: {str(e)}')
                return redirect(f"{request.path}?step=5")
            
            return redirect('dashboard:home')
        
        return redirect(f"{request.path}?step={step}")
