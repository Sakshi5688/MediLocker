from django.urls import path

from . import views

urlpatterns = [
    path("patients/", views.patient_list, name="patient_list"),
    path("patients/new/", views.register_patient, name="register_patient"),
    path("patients/<int:pk>/", views.patient_detail, name="patient_detail"),
    path("patients/<int:pk>/card/issue/", views.issue_card, name="issue_card"),
    path("patients/<int:pk>/card/block/", views.block_card, name="block_card"),
    path("my-card/", views.my_card, name="my_card"),
    path("my-card/block/", views.block_my_card, name="block_my_card"),
    path("scan/", views.scan, name="scan"),
]
