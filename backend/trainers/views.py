from django.db.models import F
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.exceptions import Conflict
from core.pagination import paginate
from core.permissions import is_admin
from core.validators import PhotoSerializer

from .models import Trainer, TrainerRating
from .serializers import TrainerRatingSerializer, TrainerSerializer

SORTS = {
    'rating_desc': [F('average_rating').desc(nulls_last=True)],
    'price_asc': ['price_per_hour'],
    'price_desc': ['-price_per_hour'],
    'experience_desc': ['-experience_years'],
}


def get_trainer(user, trainer_id):
    """Неактивные профили видны только владельцу и админу."""
    trainer = Trainer.objects.filter(pk=trainer_id).first()
    visible = trainer is not None and (
        trainer.is_active or is_admin(user)
        or (user.is_authenticated and trainer.user_id == user.id))
    if not visible:
        raise NotFound('Тренер не найден.')
    return trainer


def can_manage(user, trainer):
    return is_admin(user) or trainer.user_id == user.id


class TrainerListCreateView(APIView):
    """GET /trainers (фильтры, сортировка), POST /trainers"""

    def get_permissions(self):
        return [IsAuthenticated()] if self.request.method == 'POST' else [AllowAny()]

    def get(self, request):
        p = request.query_params
        qs = Trainer.objects.filter(is_active=True)
        if p.get('specialization'):
            qs = qs.filter(specialization__icontains=p['specialization'])
        if p.get('min_rating'):
            try:
                min_rating = float(p['min_rating'])
            except ValueError:
                raise ValidationError({'min_rating': 'Ожидается число от 1 до 5.'})
            if not 1 <= min_rating <= 5:
                raise ValidationError({'min_rating': 'Ожидается число от 1 до 5.'})
            qs = qs.filter(average_rating__gte=min_rating)
        if p.get('max_price'):
            try:
                qs = qs.filter(price_per_hour__lte=float(p['max_price']))
            except ValueError:
                raise ValidationError({'max_price': 'Ожидается число.'})
        sort = p.get('sort', 'rating_desc')
        if sort not in SORTS:
            raise ValidationError({'sort': ', '.join(SORTS)})
        qs = qs.order_by(*SORTS[sort], 'trainer_profile_id')

        page, total = paginate(request, qs)
        data = TrainerSerializer(page, many=True, context={'request': request}).data
        return Response(data, headers={'X-Total-Count': str(total)})

    def post(self, request):
        if Trainer.objects.filter(user=request.user).exists():
            raise Conflict('У вас уже есть профиль тренера.')
        ser = TrainerSerializer(data=request.data, context={'request': request})
        ser.is_valid(raise_exception=True)
        ser.save(user=request.user)
        return Response(ser.data, status=status.HTTP_201_CREATED)


class TrainerDetailView(APIView):
    """GET, PATCH, DELETE /trainers/{trainerId}"""

    def get_permissions(self):
        return [AllowAny()] if self.request.method == 'GET' else [IsAuthenticated()]

    def get(self, request, trainer_id):
        trainer = get_trainer(request.user, trainer_id)
        return Response(TrainerSerializer(trainer, context={'request': request}).data)

    def patch(self, request, trainer_id):
        trainer = get_trainer(request.user, trainer_id)
        if not can_manage(request.user, trainer):
            raise PermissionDenied('Недостаточно прав.')
        ser = TrainerSerializer(trainer, data=request.data, partial=True,
                                context={'request': request})
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)

    def delete(self, request, trainer_id):
        trainer = get_trainer(request.user, trainer_id)
        if not can_manage(request.user, trainer):
            raise PermissionDenied('Недостаточно прав.')
        trainer.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class TrainerPhotoView(APIView):
    """POST /trainers/{trainerId}/photo  (form-data: file, только владелец)"""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    def post(self, request, trainer_id):
        trainer = get_trainer(request.user, trainer_id)
        if trainer.user_id != request.user.id:
            raise PermissionDenied('Фото может загрузить только владелец профиля.')
        ser = PhotoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        f = ser.validated_data['file']
        trainer.photo.save(f.name, f, save=True)
        return Response(TrainerSerializer(trainer, context={'request': request}).data)


class TrainerRatingsView(APIView):
    """GET, POST /trainers/{trainerId}/ratings"""

    def get_permissions(self):
        return [AllowAny()] if self.request.method == 'GET' else [IsAuthenticated()]

    def get(self, request, trainer_id):
        trainer = get_trainer(request.user, trainer_id)
        qs = trainer.ratings.order_by('-created_at', '-rating_id')
        page, total = paginate(request, qs)
        return Response(TrainerRatingSerializer(page, many=True).data,
                        headers={'X-Total-Count': str(total)})

    def post(self, request, trainer_id):
        trainer = get_trainer(request.user, trainer_id)
        if trainer.user_id == request.user.id:
            raise PermissionDenied('Нельзя оценить собственный профиль.')
        if TrainerRating.objects.filter(trainer=trainer, user=request.user).exists():
            raise Conflict('Вы уже оценили этого тренера.')
        ser = TrainerRatingSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ser.save(trainer=trainer, user=request.user)   # сигнал пересчитает average_rating
        return Response(ser.data, status=status.HTTP_201_CREATED)


class TrainerRatingDetailView(APIView):
    """DELETE /trainers/{trainerId}/ratings/{ratingId}  (автор или админ)"""
    permission_classes = [IsAuthenticated]

    def delete(self, request, trainer_id, rating_id):
        rating = TrainerRating.objects.filter(pk=rating_id, trainer_id=trainer_id).first()
        if rating is None:
            raise NotFound('Оценка не найдена.')
        if not (is_admin(request.user) or rating.user_id == request.user.id):
            raise PermissionDenied('Недостаточно прав.')
        rating.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
