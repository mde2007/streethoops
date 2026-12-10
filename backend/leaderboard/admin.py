from django.contrib import admin

from .models import CourtLeaderboard


@admin.register(CourtLeaderboard)
class CourtLeaderboardAdmin(admin.ModelAdmin):
    list_display = ('court', 'rank', 'user', 'visits_count', 'updated_at')
    list_filter = ('court',)
    readonly_fields = ('court', 'user', 'visits_count', 'rank')  # считается сервером
