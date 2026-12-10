from django.urls import path

from .views import CourtLeaderboardView

urlpatterns = [
    path('courts/<int:court_id>/leaderboard', CourtLeaderboardView.as_view()),
]
