from django.contrib import admin

from .models import Trainer, TrainerRating


@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'specialization', 'experience_years',
                    'price_per_hour', 'average_rating', 'is_active')
    list_filter = ('is_active', 'specialization')
    readonly_fields = ('average_rating',)


@admin.register(TrainerRating)
class TrainerRatingAdmin(admin.ModelAdmin):
    list_display = ('trainer', 'user', 'score', 'created_at')
    list_filter = ('score',)
