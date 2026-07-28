from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from triage import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('triage.urls')),
    #path('check_status/<str:task_id>/', views.check_task_status, name='check_task_status'),
]

# Ye line Django ko batati hai ki media files kahan se uthani hain
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)