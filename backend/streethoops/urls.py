from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('v1/', include('accounts.urls')),
    path('v1/', include('courts.urls')),
    path('v1/', include('checkins.urls')),
    path('v1/', include('leaderboard.urls')),
    path('v1/', include('trainers.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
