from rest_framework import serializers

from .models import CheckIn


class CheckinSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)
    court_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = CheckIn
        fields = ['checkin_id', 'user_id', 'court_id', 'status', 'checkin_date']


class CheckinUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=CheckIn.Status.choices)
