from django.db import IntegrityError
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.exceptions import Conflict
from core.pagination import paginate
from core.utils import parse_day
from courts.models import Court
from courts.services import get_visible_court

from .models import CheckIn
from .serializers import CheckinSerializer, CheckinUpdateSerializer


class CourtCheckinsView(APIView):
    """GET /courts/{id}/checkins?date=   POST /courts/{id}/checkins"""

    def get_permissions(self):
        return [AllowAny()] if self.request.method == 'GET' else [IsAuthenticated()]

    def get(self, request, court_id):
        court = get_visible_court(request.user, court_id)
        day = parse_day(request.query_params.get('date'))
        count = court.checkins.filter(
            checkin_date=day, status=CheckIn.Status.WILL_COME).count()
        return Response({'court_id': court.pk, 'checkin_date': day,
                         'expected_players': count})

    def post(self, request, court_id):
        court = get_visible_court(request.user, court_id)
        if court.moderation_status != Court.Moderation.APPROVED:
            raise ValidationError('Площадка ещё не прошла модерацию.')
        day = parse_day(request.data.get('checkin_date'), 'checkin_date')
        if day < timezone.localdate():
            raise ValidationError({'checkin_date': 'Нельзя отмечаться в прошлом.'})
        if CheckIn.objects.filter(user=request.user, court=court, checkin_date=day).exists():
            raise Conflict('Вы уже отметились на этой площадке на эту дату.')
        try:
            checkin = CheckIn.objects.create(user=request.user, court=court, checkin_date=day)
        except IntegrityError:
            raise Conflict('Вы уже отметились на этой площадке на эту дату.')
        return Response(CheckinSerializer(checkin).data, status=status.HTTP_201_CREATED)


class CheckinDetailView(APIView):
    """PATCH /checkins/{checkinId}  - «Буду сегодня» / «Не смогу» (только владелец)"""
    permission_classes = [IsAuthenticated]

    def patch(self, request, checkin_id):
        checkin = CheckIn.objects.filter(pk=checkin_id).first()
        if checkin is None:
            raise NotFound('Отметка не найдена.')
        if checkin.user_id != request.user.id:
            raise PermissionDenied('Это чужая отметка.')
        ser = CheckinUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        checkin.status = ser.validated_data['status']
        checkin.save()   # сигнал пересчитает рейтинг игроков
        return Response(CheckinSerializer(checkin).data)


class MyCheckinsView(APIView):
    """GET /users/me/checkins?date=&page=&limit="""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = CheckIn.objects.filter(user=request.user).order_by('-checkin_date', '-checkin_id')
        if request.query_params.get('date'):
            qs = qs.filter(checkin_date=parse_day(request.query_params['date']))
        page, total = paginate(request, qs)
        return Response(CheckinSerializer(page, many=True).data,
                        headers={'X-Total-Count': str(total)})
