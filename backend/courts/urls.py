from django.urls import path

from .views import (CourtDetailView, CourtListCreateView, CourtModerationView,
                    CourtPhotoView)

urlpatterns = [
    path('courts', CourtListCreateView.as_view()),
    path('courts/<int:court_id>', CourtDetailView.as_view()),
    path('courts/<int:court_id>/photo', CourtPhotoView.as_view()),
    path('courts/<int:court_id>/moderation', CourtModerationView.as_view()),
]
