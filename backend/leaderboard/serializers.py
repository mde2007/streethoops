from rest_framework import serializers

from .models import CourtLeaderboard


class LeaderboardSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = CourtLeaderboard
        fields = ['user_id', 'user_name', 'visits_count', 'rank', 'updated_at']

    def get_user_name(self, obj):
        return obj.user.first_name or obj.user.username
