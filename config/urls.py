from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("patients.urls")),
    path("", include("records.urls")),
    path("", include("accounts.urls")),
]
