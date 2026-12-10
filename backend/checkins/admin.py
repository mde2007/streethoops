from django.contrib import admin

from .models import CheckIn


@admin.register(CheckIn)
class CheckInAdmin(admin.ModelAdmin):
    list_display = ('checkin_id', 'user', 'court', 'status', 'checkin_date')
    list_filter = ('status', 'checkin_date')
