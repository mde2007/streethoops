from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver


class Trainer(models.Model):
    trainer_profile_id = models.AutoField(primary_key=True)
    # Бизнес-правило: у пользователя один профиль тренера (связь 1:1)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name='trainer_profile', verbose_name='Пользователь')
    display_name = models.CharField('Имя в каталоге', max_length=100)
    about = models.TextField('О себе', blank=True)
    specialization = models.CharField('Специализация', max_length=100)
    experience_years = models.PositiveIntegerField('Стаж, лет')
    price_per_hour = models.DecimalField('Цена за час', max_digits=8, decimal_places=2,
                                         validators=[MinValueValidator(0)])
    contact_info = models.CharField('Контакты', max_length=255)
    photo = models.ImageField('Фото', upload_to='trainers/%Y/%m/%d', blank=True, null=True)
    is_active = models.BooleanField('Показывать в каталоге', default=True)
    average_rating = models.DecimalField('Средний рейтинг', max_digits=3, decimal_places=2,
                                         null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Тренер'
        verbose_name_plural = 'Тренеры'
        indexes = [models.Index(fields=['is_active', 'specialization'], name='idx_trainers_list')]

    def update_average_rating(self):
        avg = self.ratings.aggregate(a=Avg('score'))['a']
        self.average_rating = round(avg, 2) if avg is not None else None
        self.save(update_fields=['average_rating', 'updated_at'])

    def __str__(self):
        return self.display_name


class TrainerRating(models.Model):
    rating_id = models.AutoField(primary_key=True)
    trainer = models.ForeignKey(Trainer, on_delete=models.CASCADE,
                                related_name='ratings', verbose_name='Тренер')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='given_ratings', verbose_name='Автор оценки')
    score = models.PositiveSmallIntegerField(
        'Оценка', validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.CharField('Отзыв', max_length=500, blank=True)
    created_at = models.DateTimeField('Дата', auto_now_add=True)

    class Meta:
        verbose_name = 'Оценка тренера'
        verbose_name_plural = 'Оценки тренеров'
        constraints = [
            # Бизнес-правило: повторная оценка того же тренера запрещена (409)
            models.UniqueConstraint(fields=['trainer', 'user'], name='uniq_rating_trainer_user'),
        ]
        indexes = [models.Index(fields=['trainer'], name='idx_ratings_trainer')]

    def clean(self):
        # Бизнес-правило: нельзя оценить собственный профиль (403)
        if self.trainer_id and self.user_id and self.trainer.user_id == self.user_id:
            raise ValidationError('Нельзя оценить собственный профиль тренера.')

    def __str__(self):
        return f'{self.trainer} - {self.score}'


@receiver([post_save, post_delete], sender=TrainerRating)
def recalc_trainer_rating(sender, instance, **kwargs):
    """Средний рейтинг пересчитывается при создании/изменении/удалении оценки."""
    trainer = Trainer.objects.filter(pk=instance.trainer_id).first()
    if trainer:  # тренер мог быть удалён каскадом
        trainer.update_average_rating()
