from django.db.models import Q
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken

from core.exceptions import Unauthorized

from .models import User
from .serializers import (UserCreateSerializer, UserPublicSerializer,
                          UserUpdateSerializer)


class RegisterView(APIView):
    """POST /auth/register"""
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        ser = UserCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        email, phone = d.get('email') or None, d.get('phone') or None
        user = User.objects.create_user(
            username=email or phone, email=email, phone=phone,
            password=d['password'], first_name=d['name'], role=User.Role.PLAYER)
        return Response(UserPublicSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """POST /auth/login  (login = email, телефон или username)"""
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        login = request.data.get('login')
        password = request.data.get('password')
        if not login or not password:
            raise ValidationError('Поля login и password обязательны.')
        user = User.objects.filter(
            Q(email__iexact=login) | Q(phone=login) | Q(username=login)).first()
        if user is None or not user.is_active or not user.check_password(password):
            raise Unauthorized('Неверный логин или пароль.')
        token = RefreshToken.for_user(user).access_token
        return Response({
            'access_token': str(token),
            'token_type': 'Bearer',
            'expires_in': int(api_settings.ACCESS_TOKEN_LIFETIME.total_seconds()),
            'user': UserPublicSerializer(user).data,
        })


class MeView(APIView):
    """GET, PATCH /users/me"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserPublicSerializer(request.user).data)

    def patch(self, request):
        ser = UserUpdateSerializer(data=request.data, context={'request': request})
        ser.is_valid(raise_exception=True)
        d, user = ser.validated_data, request.user
        if 'name' in d:
            user.first_name = d['name']
        if 'email' in d:
            user.email = d['email'] or None
        if 'phone' in d:
            user.phone = d['phone'] or None
        if 'password' in d:
            user.set_password(d['password'])
        user.save()
        return Response(UserPublicSerializer(user).data)
