from datetime import timedelta

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, FormView, ListView

from . import services
from .forms import PollForm
from .models import Poll

POPULAR_WINDOW = timedelta(days=7)


class PollListView(ListView):
    template_name = "polls/list.html"
    context_object_name = "polls"
    paginate_by = 20
    page_kwarg = "sayfa"

    def get_queryset(self):
        polls = Poll.objects.visible().for_cards()
        if self.is_popular():
            since = timezone.now() - POPULAR_WINDOW
            polls = polls.annotate(
                recent_votes=Count("votes", filter=Q(votes__created_at__gte=since))
            ).order_by("-recent_votes", "-created_at", "-id")
        return polls

    def is_popular(self):
        return self.request.GET.get("sira") == "populer"

    def get_context_data(self, **kwargs):
        sort = "populer" if self.is_popular() else "yeni"
        return super().get_context_data(sort=sort, **kwargs)


class PollDetailView(DetailView):
    template_name = "polls/detail.html"
    context_object_name = "poll"

    def get_queryset(self):
        return Poll.objects.visible().for_cards()


class PollCreateView(LoginRequiredMixin, FormView):
    template_name = "polls/create.html"
    form_class = PollForm
    login_url = reverse_lazy("signup")

    def form_valid(self, form):
        data = form.cleaned_data
        try:
            poll = services.create_poll(
                self.request.user, data["question"], data["description"], data["options"]
            )
        except services.PollLimitReached:
            form.add_error(
                None,
                f"24 saatte en fazla {services.DAILY_POLL_LIMIT} anket açabilirsin. "
                "Biraz sonra tekrar dene.",
            )
            return self.form_invalid(form)
        return redirect("poll_detail", pk=poll.pk)


class MyPollsView(LoginRequiredMixin, ListView):
    template_name = "polls/mine.html"
    context_object_name = "polls"
    paginate_by = 20
    page_kwarg = "sayfa"

    def get_queryset(self):
        return Poll.objects.filter(author=self.request.user).for_cards()


@require_POST
def delete_poll(request, pk):
    # Sahibi olmayan herkes (misafir dahil) 404 görür.
    get_object_or_404(Poll, pk=pk, author_id=request.user.pk).delete()
    return redirect("my_polls")
