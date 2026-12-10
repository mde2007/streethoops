from django.urls import path

from .views import CheckinDetailView, CourtCheckinsView, MyCheckinsView

urlpatterns = [
    path('courts/<int:court_id>/checkins', CourtCheckinsView.as_view()),
    path('checkins/<int:checkin_id>', CheckinDetailView.as_view()),
    path('users/me/checkins', MyCheckinsView.as_view()),
]
