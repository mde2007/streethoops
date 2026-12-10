from rest_framework import serializers

from core.utils import media_url

from .models import Court


class CourtSerializer(serializers.ModelSerializer):
    photo_url = serializers.SerializerMethodField()
    expected_players_today = serializers.IntegerField(read_only=True)

    class Meta:
        model = Court
        fields = ['court_id', 'address', 'latitude', 'longitude', 'surface_type',
                  'has_lighting', 'is_paid', 'photo_url', 'moderation_status',
                  'expected_players_today']
        read_only_fields = ['court_id', 'moderation_status']

    def get_photo_url(self, obj):
        return media_url(self.context.get('request'), obj.photo)


class ModerationSerializer(serializers.Serializer):
    moderation_status = serializers.ChoiceField(choices=Court.Moderation.choices)
