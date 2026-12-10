from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.pagination import paginate
from courts.services import get_visible_court

from .models import CourtLeaderboard
from .serializers import LeaderboardSerializer


class CourtLeaderboardView(APIView):
    """GET /courts/{courtId}/leaderboard?page=&limit="""
    permission_classes = [AllowAny]

    def get(self, request, court_id):
        court = get_visible_court(request.user, court_id)
        qs = (CourtLeaderboard.objects.filter(court=court)
              .select_related('user').order_by('rank'))
        page, total = paginate(request, qs)
        return Response(LeaderboardSerializer(page, many=True).data,
                        headers={'X-Total-Count': str(total)})
