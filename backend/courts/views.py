import math

from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.pagination import paginate
from core.permissions import is_admin
from core.utils import parse_bool
from core.validators import PhotoSerializer

from .models import Court
from .serializers import CourtSerializer, ModerationSerializer
from .services import distance_m, get_visible_court


class CourtListCreateView(APIView):
    """GET /courts (фильтры, поиск рядом), POST /courts"""

    def get_permissions(self):
        return [IsAuthenticated()] if self.request.method == 'POST' else [AllowAny()]

    def get(self, request):
        p = request.query_params
        qs = Court.objects.all().order_by('court_id')

        if is_admin(request.user):
            ms = p.get('moderation_status')
            if ms:
                if ms not in Court.Moderation.values:
                    raise ValidationError({'moderation_status': 'pending, approved или rejected.'})
                qs = qs.filter(moderation_status=ms)
        else:
            qs = qs.filter(moderation_status=Court.Moderation.APPROVED)

        surface = p.get('surface_type')
        if surface:
            if surface not in Court.Surface.values:
                raise ValidationError({'surface_type': 'asphalt, rubber или parquet.'})
            qs = qs.filter(surface_type=surface)
        is_paid = parse_bool(p.get('is_paid'), 'is_paid')
        if is_paid is not None:
            qs = qs.filter(is_paid=is_paid)
        lighting = parse_bool(p.get('has_lighting'), 'has_lighting')
        if lighting is not None:
            qs = qs.filter(has_lighting=lighting)

        items = qs
        if p.get('lat') or p.get('lng'):
            try:
                lat, lng = float(p['lat']), float(p['lng'])
                radius = float(p.get('radius_m', 5000))
            except (KeyError, ValueError):
                raise ValidationError('Для поиска рядом нужны числа lat, lng (и radius_m).')
            dlat = radius / 111_320
            dlng = radius / (111_320 * max(math.cos(math.radians(lat)), 0.01))
            qs = qs.filter(latitude__range=(lat - dlat, lat + dlat),
                           longitude__range=(lng - dlng, lng + dlng))
            items = sorted(
                (c for c in qs if distance_m(lat, lng, c.latitude, c.longitude) <= radius),
                key=lambda c: distance_m(lat, lng, c.latitude, c.longitude))

        page, total = paginate(request, items)
        data = CourtSerializer(page, many=True, context={'request': request}).data
        return Response(data, headers={'X-Total-Count': str(total)})

    def post(self, request):
        ser = CourtSerializer(data=request.data, context={'request': request})
        ser.is_valid(raise_exception=True)
        ser.save(created_by=request.user)   # статус pending ставится по умолчанию
        return Response(ser.data, status=status.HTTP_201_CREATED)


class CourtDetailView(APIView):
    """GET, PATCH, DELETE /courts/{courtId}"""

    def get_permissions(self):
        return [AllowAny()] if self.request.method == 'GET' else [IsAuthenticated()]

    def get(self, request, court_id):
        court = get_visible_court(request.user, court_id)
        return Response(CourtSerializer(court, context={'request': request}).data)

    def patch(self, request, court_id):
        court = get_visible_court(request.user, court_id)
        if not (is_admin(request.user) or court.created_by_id == request.user.id):
            raise PermissionDenied('Недостаточно прав.')
        ser = CourtSerializer(court, data=request.data, partial=True,
                              context={'request': request})
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)

    def delete(self, request, court_id):
        if not is_admin(request.user):
            raise PermissionDenied('Удалять площадки может только администратор.')
        get_visible_court(request.user, court_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CourtPhotoView(APIView):
    """POST /courts/{courtId}/photo  (form-data: file)"""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    def post(self, request, court_id):
        court = get_visible_court(request.user, court_id)
        if not (is_admin(request.user) or court.created_by_id == request.user.id):
            raise PermissionDenied('Недостаточно прав.')
        ser = PhotoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        f = ser.validated_data['file']
        court.photo.save(f.name, f, save=True)
        return Response(CourtSerializer(court, context={'request': request}).data)


class CourtModerationView(APIView):
    """PATCH /courts/{courtId}/moderation  (только админ)"""
    permission_classes = [IsAuthenticated]

    def patch(self, request, court_id):
        if not is_admin(request.user):
            raise PermissionDenied('Модерация доступна только администратору.')
        court = get_visible_court(request.user, court_id)
        ser = ModerationSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        court.moderation_status = ser.validated_data['moderation_status']
        court.save(update_fields=['moderation_status'])
        return Response(CourtSerializer(court, context={'request': request}).data)
