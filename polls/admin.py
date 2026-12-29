from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.http import HttpResponseNotAllowed, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.http import url_has_allowed_host_and_scheme

from .models import Option, Poll, Report


def visibility_button(poll):
    """Listedeki tek tıkla gizleme düğmesi.

    Yönetim listesi zaten CSRF anahtarı taşıyan bir formdur; `formaction` o formu
    gizleme adresine gönderir.
    """
    if poll.deleted_at:
        return "Sahibi sildi"
    return format_html(
        '<button type="submit" class="button" formaction="{}" name="hide" value="{}">{}</button>',
        reverse("admin:polls_poll_visibility", args=[poll.pk]),
        "0" if poll.is_hidden else "1",
        "Yayına al" if poll.is_hidden else "Gizle",
    )


class OptionInline(admin.TabularInline):
    model = Option
    extra = 0
    max_num = 5


@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    list_display = ["question", "author", "report_count", "is_hidden", "visibility", "created_at"]
    list_filter = ["is_hidden", "created_at"]
    list_select_related = ["author"]
    search_fields = ["question", "author__username"]
    raw_id_fields = ["author"]
    readonly_fields = ["deleted_at"]
    inlines = [OptionInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(report_count=Count("reports"))

    @admin.display(description="bildirim", ordering="report_count")
    def report_count(self, poll):
        return poll.report_count

    @admin.display(description="işlem")
    def visibility(self, poll):
        return visibility_button(poll)

    def get_urls(self):
        view = self.admin_site.admin_view(self.set_visibility)
        return [
            path("<int:pk>/gorunurluk/", view, name="polls_poll_visibility")
        ] + super().get_urls()

    def set_visibility(self, request, pk):
        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        poll = get_object_or_404(Poll, pk=pk)
        if not self.has_change_permission(request, poll):
            raise PermissionDenied
        poll.is_hidden = request.POST.get("hide") == "1"
        poll.save(update_fields=["is_hidden"])
        result = "gizlendi" if poll.is_hidden else "yeniden yayında"
        self.log_change(request, poll, f"Anket {result}.")
        self.message_user(request, f"“{poll}” {result}.", messages.SUCCESS)

        back = request.META.get("HTTP_REFERER", "")
        if not url_has_allowed_host_and_scheme(
            back, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            back = reverse("admin:polls_poll_changelist")
        return HttpResponseRedirect(back)


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["created_at", "reason", "poll_link", "note", "user", "visibility"]
    list_display_links = ["created_at"]
    list_filter = ["reason", "poll__is_hidden", "created_at"]
    list_select_related = ["poll", "user"]
    search_fields = ["poll__question", "note"]
    fields = readonly_fields = ["poll_link", "reason", "note", "user", "created_at"]

    def has_add_permission(self, request):
        return False

    @admin.display(description="anket", ordering="poll__question")
    def poll_link(self, report):
        url = reverse("admin:polls_poll_change", args=[report.poll_id])
        return format_html('<a href="{}">{}</a>', url, report.poll)

    @admin.display(description="işlem")
    def visibility(self, report):
        return visibility_button(report.poll)
