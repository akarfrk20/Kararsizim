from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, FormView, ListView

from . import services
from .forms import PollForm, ReportForm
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
        context = super().get_context_data(sort=sort, **kwargs)
        services.prepare_cards(context["polls"], self.request)
        return context


class PollDetailView(DetailView):
    template_name = "polls/detail.html"
    context_object_name = "poll"

    def get_queryset(self):
        return Poll.objects.visible().for_cards()

    def get_context_data(self, **kwargs):
        services.prepare_cards([self.object], self.request)
        return super().get_context_data(**kwargs)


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
        messages.success(self.request, "Anketin yayında! Bağlantısını paylaş, oylar gelsin.")
        return redirect("poll_detail", pk=poll.pk)


class MyPollsView(LoginRequiredMixin, ListView):
    template_name = "polls/mine.html"
    context_object_name = "polls"
    paginate_by = 20
    page_kwarg = "sayfa"

    def get_queryset(self):
        return Poll.objects.not_deleted().filter(author=self.request.user).for_cards()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        services.prepare_cards(context["polls"], self.request)
        return context


@require_POST
def vote(request, pk):
    poll = get_object_or_404(Poll.objects.visible(), pk=pk)
    # Seçenek yalnızca bu anketin içinden aranır.
    chosen = request.POST.get("option")
    option = next((o for o in poll.options.all() if str(o.pk) == chosen), None)
    if option is None:
        raise Http404

    voter = services.identify_voter(request)
    notice = ""
    if not services.hit_guest_limit(request, voter, "guest_vote", poll.pk):
        notice = "Bu ağdan bu ankete çok fazla misafir oyu geldi. Giriş yapıp oy verebilirsin."
    elif not services.cast_vote(option, **voter):
        notice = "Bu ankette zaten oy verdin."

    if request.headers.get("X-Requested-With") == "fetch":
        poll = get_object_or_404(Poll.objects.visible().for_cards(), pk=pk)
        services.prepare_cards([poll], request)
        context = {"poll": poll, "notice": notice, "is_detail": "detail" in request.POST}
        response = render(request, "polls/_poll_card.html", context)
    else:
        if notice:
            messages.info(request, notice)
        response = redirect("poll_detail", pk=pk)
    if voter["voter_key"]:
        services.set_voter_cookie(response, voter["voter_key"])
    return response


class ReportView(FormView):
    template_name = "polls/report.html"
    form_class = ReportForm

    def dispatch(self, request, *args, **kwargs):
        self.poll = get_object_or_404(Poll.objects.visible(), pk=kwargs["pk"])
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        voter = services.identify_voter(self.request)
        if not services.hit_guest_limit(self.request, voter, "guest_report"):
            form.add_error(None, "Bu ağdan çok fazla bildirim geldi. Bir saat sonra tekrar dene.")
            return self.form_invalid(form)
        if services.report_poll(self.poll, **form.cleaned_data, **voter):
            messages.success(self.request, "Teşekkürler, bildirimini aldık. İnceleyeceğiz.")
        else:
            messages.info(self.request, "Bu anketi zaten bildirmiştin.")
        response = redirect("poll_detail", pk=self.poll.pk)
        if voter["voter_key"]:
            services.set_voter_cookie(response, voter["voter_key"])
        return response

    def get_context_data(self, **kwargs):
        return super().get_context_data(poll=self.poll, **kwargs)


@require_POST
def delete_poll(request, pk):
    # Sahibi olmayan herkes (misafir dahil) 404 görür.
    poll = get_object_or_404(Poll.objects.not_deleted(), pk=pk, author_id=request.user.pk)
    services.delete_poll(poll)
    messages.success(request, "Anketin silindi.")
    return redirect("my_polls")
