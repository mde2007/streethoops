from django.urls import path

from .views import (TrainerDetailView, TrainerListCreateView, TrainerPhotoView,
                    TrainerRatingDetailView, TrainerRatingsView)

urlpatterns = [
    path('trainers', TrainerListCreateView.as_view()),
    path('trainers/<int:trainer_id>', TrainerDetailView.as_view()),
    path('trainers/<int:trainer_id>/photo', TrainerPhotoView.as_view()),
    path('trainers/<int:trainer_id>/ratings', TrainerRatingsView.as_view()),
    path('trainers/<int:trainer_id>/ratings/<int:rating_id>', TrainerRatingDetailView.as_view()),
]
