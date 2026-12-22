from django.contrib import admin

from .models import Option, Poll


class OptionInline(admin.TabularInline):
    model = Option
    extra = 0
    max_num = 5


@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    list_display = ["question", "author", "is_hidden", "created_at"]
    list_filter = ["is_hidden", "created_at"]
    list_select_related = ["author"]
    search_fields = ["question", "author__username"]
    raw_id_fields = ["author"]
    inlines = [OptionInline]
