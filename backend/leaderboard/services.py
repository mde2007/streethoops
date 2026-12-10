from django.db import transaction
from django.db.models import Count

from .models import CourtLeaderboard


def recalculate_leaderboard(court):
    """Пересчёт рейтинга: число отметок «Буду сегодня» у каждого игрока на площадке."""
    from checkins.models import CheckIn

    rows = (CheckIn.objects
            .filter(court=court, status=CheckIn.Status.WILL_COME)
            .values('user')
            .annotate(visits=Count('pk'))
            .order_by('-visits', 'user'))

    with transaction.atomic():
        CourtLeaderboard.objects.filter(court=court).delete()
        CourtLeaderboard.objects.bulk_create([
            CourtLeaderboard(court=court, user_id=r['user'],
                             visits_count=r['visits'], rank=place)
            for place, r in enumerate(rows, start=1)
        ])
