from django.conf import settings
from django.db import models


class CourtLeaderboard(models.Model):
    leaderboard_id = models.AutoField(primary_key=True)
    court = models.ForeignKey('courts.Court', on_delete=models.CASCADE,
                              related_name='leaderboard', verbose_name='Площадка')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='leaderboard_rows', verbose_name='Игрок')
    visits_count = models.PositiveIntegerField('Посещений', default=0)
    rank = models.PositiveIntegerField('Место')
    updated_at = models.DateTimeField('Обновлено', auto_now=True)

    class Meta:
        verbose_name = 'Строка рейтинга'
        verbose_name_plural = 'Рейтинг игроков'
        ordering = ['court', 'rank']
        constraints = [
            models.UniqueConstraint(fields=['court', 'user'], name='uniq_leader_court_user'),
        ]
        indexes = [models.Index(fields=['court', 'rank'], name='idx_leader_rank')]

    def __str__(self):
        return f'#{self.rank} {self.user} ({self.visits_count})'
