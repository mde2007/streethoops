from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Court(models.Model):
    class Surface(models.TextChoices):
        ASPHALT = 'asphalt', 'Асфальт'
        RUBBER = 'rubber', 'Резина'
        PARQUET = 'parquet', 'Паркет'

    class Moderation(models.TextChoices):
        PENDING = 'pending', 'На проверке'
        APPROVED = 'approved', 'Одобрена'
        REJECTED = 'rejected', 'Отклонена'

    court_id = models.AutoField(primary_key=True)
    address = models.CharField('Адрес', max_length=255)
    latitude = models.FloatField(
        'Широта', validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.FloatField(
        'Долгота', validators=[MinValueValidator(-180), MaxValueValidator(180)])
    surface_type = models.CharField('Покрытие', max_length=10, choices=Surface.choices)
    has_lighting = models.BooleanField('Есть освещение', default=False)
    is_paid = models.BooleanField('Платная', default=False)
    photo = models.ImageField('Фото', upload_to='courts/%Y/%m/%d', blank=True, null=True)
    # Бизнес-правило: новая площадка всегда на модерации
    moderation_status = models.CharField(
        'Статус модерации', max_length=10,
        choices=Moderation.choices, default=Moderation.PENDING)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name='courts', verbose_name='Автор')

    class Meta:
        verbose_name = 'Площадка'
        verbose_name_plural = 'Площадки'
        indexes = [
            models.Index(fields=['moderation_status', 'surface_type',
                                 'is_paid', 'has_lighting'], name='idx_courts_filters'),
            models.Index(fields=['latitude', 'longitude'], name='idx_courts_geo'),
        ]

    @property
    def expected_players_today(self):
        """Счётчик не хранится, а считается по отметкам «Буду сегодня» за сегодня."""
        return self.checkins.filter(
            checkin_date=timezone.localdate(), status='Буду сегодня').count()

    def __str__(self):
        return f'{self.address} ({self.get_surface_type_display()})'
