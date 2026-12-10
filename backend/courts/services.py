import math

from rest_framework.exceptions import NotFound

from core.permissions import is_admin

from .models import Court


def get_visible_court(user, court_id):
    """Одобренные площадки видны всем, неодобренные - только автору и админу."""
    court = Court.objects.filter(pk=court_id).first()
    visible = court is not None and (
        court.moderation_status == Court.Moderation.APPROVED
        or is_admin(user)
        or (user.is_authenticated and court.created_by_id == user.id))
    if not visible:
        raise NotFound('Площадка не найдена.')
    return court


def distance_m(lat1, lng1, lat2, lng2):
    """Расстояние между точками в метрах (формула гаверсинусов)."""
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))
