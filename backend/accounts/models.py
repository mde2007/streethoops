from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models


class User(AbstractUser):
    """Пользователь. Пароль хранится в виде хеша (поле password из AbstractUser)."""

    class Role(models.TextChoices):
        PLAYER = 'player', 'Игрок'
        ADMIN = 'admin', 'Администратор'

    email = models.EmailField('Email', unique=True, null=True, blank=True)
    phone = models.CharField(
        'Телефон', max_length=20, unique=True, null=True, blank=True,
        validators=[RegexValidator(r'^\+7\d{10}$', 'Формат: +7XXXXXXXXXX')],
    )
    role = models.CharField('Роль', max_length=10,
                            choices=Role.choices, default=Role.PLAYER)

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def clean(self):
        super().clean()
        if not self.is_superuser and not self.email and not self.phone:
            raise ValidationError('Укажите email или телефон.')

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username
