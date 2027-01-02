from django.urls import path

from . import views

urlpatterns = [
    path("records/add/", views.add_record, name="add_record"),
    path("my-records/", views.my_records, name="my_records"),
    path("records/<int:pk>/file/", views.download, name="download_report"),
]
