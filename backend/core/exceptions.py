from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = 'Дубликат записи.'
    default_code = 'conflict'


class Unauthorized(APIException):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = 'Не авторизован.'
    default_code = 'unauthorized'


CODES = {
    400: 'validation_error',
    401: 'unauthorized',
    403: 'forbidden',
    404: 'not_found',
    405: 'method_not_allowed',
    409: 'conflict',
}


def _flatten(data):
    if isinstance(data, dict):
        if set(data) == {'detail'}:
            return _flatten(data['detail'])
        parts = []
        for key, value in data.items():
            text = _flatten(value)
            parts.append(text if key == 'non_field_errors' else f'{key}: {text}')
        return '; '.join(parts)
    if isinstance(data, (list, tuple)):
        return '; '.join(_flatten(i) for i in data)
    return str(data)


def custom_exception_handler(exc, context):
    """Единый формат ошибки: {"code": "...", "message": "..."}"""
    response = exception_handler(exc, context)
    if response is not None:
        response.data = {
            'code': CODES.get(response.status_code, 'error'),
            'message': _flatten(response.data),
        }
    return response
