from django.contrib import admin

from .models import Court


@admin.register(Court)
class CourtAdmin(admin.ModelAdmin):
    list_display = ('court_id', 'address', 'surface_type', 'has_lighting',
                    'is_paid', 'moderation_status', 'players_today')
    list_filter = ('surface_type', 'is_paid', 'has_lighting', 'moderation_status')
    list_editable = ('moderation_status',)
    search_fields = ('address',)

    @admin.display(description='Ожидается игроков')
    def players_today(self, obj):
        return obj.expected_players_today
