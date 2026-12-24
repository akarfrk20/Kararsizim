from django.urls import path

from . import views

urlpatterns = [
    path("", views.PollListView.as_view(), name="home"),
    path("anket/yeni/", views.PollCreateView.as_view(), name="poll_create"),
    path("anket/<int:pk>/", views.PollDetailView.as_view(), name="poll_detail"),
    path("anket/<int:pk>/oy/", views.vote, name="poll_vote"),
    path("anket/<int:pk>/bildir/", views.ReportView.as_view(), name="poll_report"),
    path("anket/<int:pk>/sil/", views.delete_poll, name="poll_delete"),
    path("anketlerim/", views.MyPollsView.as_view(), name="my_polls"),
]
