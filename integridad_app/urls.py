from django.urls import path
from . import views

urlpatterns = [
    path("ingest/", views.ingest, name="ingest"),
    path("integrity/stats/", views.integrity_stats, name="integrity_stats"),
]
