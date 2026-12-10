from rest_framework import serializers

from core.utils import media_url

from .models import Trainer, TrainerRating


class TrainerSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = Trainer
        fields = ['trainer_profile_id', 'user_id', 'display_name', 'about',
                  'specialization', 'experience_years', 'price_per_hour',
                  'contact_info', 'photo_url', 'is_active', 'average_rating']
        read_only_fields = ['trainer_profile_id', 'average_rating']

    def get_photo_url(self, obj):
        return media_url(self.context.get('request'), obj.photo)


class TrainerRatingSerializer(serializers.ModelSerializer):
    trainer_profile_id = serializers.IntegerField(source='trainer_id', read_only=True)
    user_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = TrainerRating
        fields = ['rating_id', 'trainer_profile_id', 'user_id', 'score',
                  'comment', 'created_at']
        read_only_fields = ['rating_id', 'created_at']
