from django.urls import path, include

urlpatterns = [
    path("api/", include("integridad_app.urls")),
]
