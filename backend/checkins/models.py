from django.conf import settings
from django.db import models
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.utils import timezone


class CheckIn(models.Model):
    class Status(models.TextChoices):
        WILL_COME = 'Буду сегодня', 'Буду сегодня'
        CANT_COME = 'Не смогу', 'Не смогу'

    checkin_id = models.AutoField(primary_key=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='checkins', verbose_name='Игрок')
    court = models.ForeignKey('courts.Court', on_delete=models.CASCADE,
                              related_name='checkins', verbose_name='Площадка')
    status = models.CharField('Статус', max_length=15,
                              choices=Status.choices, default=Status.WILL_COME)
    checkin_date = models.DateField('Дата', default=timezone.localdate)
    created_at = models.DateTimeField('Создано', auto_now_add=True)

    class Meta:
        verbose_name = 'Отметка'
        verbose_name_plural = 'Отметки'
        constraints = [
            # Бизнес-правило: один игрок - одна отметка на площадке в день (API -> 409)
            models.UniqueConstraint(fields=['user', 'court', 'checkin_date'],
                                    name='uniq_checkin_user_court_date'),
        ]
        indexes = [
            models.Index(fields=['court', 'checkin_date', 'status'], name='idx_checkins_court'),
            models.Index(fields=['user', 'checkin_date'], name='idx_checkins_user'),
        ]

    def __str__(self):
        return f'{self.user} - {self.court_id} - {self.status}'


@receiver([post_save, post_delete], sender=CheckIn)
def update_leaderboard(sender, instance, **kwargs):
    """При любом изменении отметки пересчитываем рейтинг игроков площадки."""
    from courts.models import Court
    from leaderboard.services import recalculate_leaderboard
    court = Court.objects.filter(pk=instance.court_id).first()
    if court:  # площадка могла быть удалена каскадом
        recalculate_leaderboard(court)
