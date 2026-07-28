from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('submit/', views.triage_form, name='triage_form'),  # Naya route add kiya
]