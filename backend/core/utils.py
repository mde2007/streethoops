import datetime

from django.utils import timezone
from rest_framework.exceptions import ValidationError


def parse_bool(value, name):
    if value is None:
        return None
    v = value.lower()
    if v in ('true', '1'):
        return True
    if v in ('false', '0'):
        return False
    raise ValidationError({name: 'Ожидается true или false.'})


def parse_day(value, name='date'):
    if not value:
        return timezone.localdate()
    try:
        return datetime.date.fromisoformat(str(value))
    except ValueError:
        raise ValidationError({name: 'Формат даты: ГГГГ-ММ-ДД.'})


def media_url(request, file_field):
    if not file_field:
        return None
    return request.build_absolute_uri(file_field.url) if request else file_field.url
