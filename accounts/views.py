from urllib.parse import urlsplit

from django.contrib import messages
from django.contrib.auth import login, views as auth_views
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.generic import FormView

from . import ratelimit
from .forms import LoginForm, SignupForm


class GuestPageMixin(auth_views.RedirectURLMixin):
    """Giriş yapmış kişiyi yönlendirir; `next` değerini güvenli biçimde taşır."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return HttpResponseRedirect(self.get_success_url())
        return super().dispatch(request, *args, **kwargs)

    def get_redirect_url(self):
        # Dış adresleri üst sınıf eler. Giriş/kayıt sayfasına dönmek ise döngü yaratır.
        url = super().get_redirect_url()
        if urlsplit(url).path in {reverse("login"), reverse("signup")}:
            return ""
        return url


class LoginView(GuestPageMixin, auth_views.LoginView):
    form_class = LoginForm
    template_name = "accounts/login.html"


@method_decorator([sensitive_post_parameters(), never_cache], name="dispatch")
class SignupView(GuestPageMixin, FormView):
    form_class = SignupForm
    template_name = "accounts/signup.html"
    next_page = "home"

    def form_valid(self, form):
        if not ratelimit.hit("signup", ratelimit.client_network(self.request)):
            form.add_error(None, "Bu ağdan çok fazla hesap açıldı. Bir saat sonra tekrar dene.")
            return self.form_invalid(form)
        user = form.save()
        login(self.request, user)
        messages.success(self.request, f"Hoş geldin, @{user.username}!")
        return HttpResponseRedirect(self.get_success_url())

    def get_context_data(self, **kwargs):
        return super().get_context_data(next=self.get_redirect_url(), **kwargs)
