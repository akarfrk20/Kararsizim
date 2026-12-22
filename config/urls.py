from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("", include("polls.urls")),
    path("", include("accounts.urls")),
    path("yonetim/", admin.site.urls),
]
