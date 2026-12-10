from rest_framework import serializers

from core.exceptions import Conflict

from .models import User

PHONE_RE = r'^\+7\d{10}$'


class UserPublicSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source='id', read_only=True)
    name = serializers.CharField(source='first_name', read_only=True)
    registration_date = serializers.DateTimeField(source='date_joined', read_only=True)

    class Meta:
        model = User
        fields = ['user_id', 'name', 'email', 'phone', 'role', 'registration_date']


class UserCreateSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=2, max_length=150)
    email = serializers.EmailField(required=False, allow_null=True)
    phone = serializers.RegexField(PHONE_RE, required=False, allow_null=True)
    password = serializers.CharField(min_length=8, write_only=True)

    def validate(self, attrs):
        email, phone = attrs.get('email'), attrs.get('phone')
        if not email and not phone:
            raise serializers.ValidationError('Укажите email или телефон.')
        if email and User.objects.filter(email__iexact=email).exists():
            raise Conflict('Email уже занят.')
        if phone and User.objects.filter(phone=phone).exists():
            raise Conflict('Телефон уже занят.')
        return attrs


class UserUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=2, max_length=150, required=False)
    email = serializers.EmailField(required=False, allow_null=True)
    phone = serializers.RegexField(PHONE_RE, required=False, allow_null=True)
    password = serializers.CharField(min_length=8, write_only=True, required=False)

    def validate(self, attrs):
        user = self.context['request'].user
        email, phone = attrs.get('email'), attrs.get('phone')
        if email and User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
            raise Conflict('Email уже занят.')
        if phone and User.objects.filter(phone=phone).exclude(pk=user.pk).exists():
            raise Conflict('Телефон уже занят.')
        new_email = attrs['email'] if 'email' in attrs else user.email
        new_phone = attrs['phone'] if 'phone' in attrs else user.phone
        if not user.is_superuser and not new_email and not new_phone:
            raise serializers.ValidationError('Нужен хотя бы email или телефон.')
        return attrs
