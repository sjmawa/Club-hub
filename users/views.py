from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth import logout, get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import FormView
from users.forms import CustomRegisterForm, LoginForm

User = get_user_model()


class SignUpView(FormView):
    template_name = 'registration/sign_up.html'
    form_class = CustomRegisterForm
    success_url = reverse_lazy('sign-in')

    def form_valid(self, form):
        user = form.save(commit=False)
        user.set_password(form.cleaned_data.get('password1'))
        user.is_active = False
        user.save()
        messages.success(
            self.request,
            "A confirmation email has been sent. Please check your inbox to activate your account.",
        )
        return super().form_valid(form)


class SignInView(LoginView):
    template_name = 'registration/login.html'
    authentication_form = LoginForm

    def form_invalid(self, form):
        messages.error(self.request, "Invalid username or password.")
        return super().form_invalid(form)


class ActivateUserView(View):
    def get(self, request, user_id, token):
        try:
            user = User.objects.get(id=user_id)
            if default_token_generator.check_token(user, token):
                user.is_active = True
                user.save()
                messages.success(request, "Your account has been activated! Please log in.")
            else:
                messages.error(request, "Activation link is invalid or has expired.")
        except User.DoesNotExist:
            messages.error(request, "User does not exist.")
        return redirect('sign-in')


class SignOutView(LoginRequiredMixin, View):
    def _logout(self, request):
        logout(request)
        messages.success(request, "You have been logged out successfully.")
        return redirect('home')

    def get(self, request):
        return self._logout(request)

    def post(self, request):
        return self._logout(request)