from rest_framework.exceptions import ValidationError


def paginate(request, items, default_limit=20, max_limit=100):
    """Возвращает (срез, всего). Параметры: ?page=1&limit=20"""
    try:
        page = int(request.query_params.get('page', 1))
        limit = int(request.query_params.get('limit', default_limit))
    except ValueError:
        raise ValidationError('page и limit должны быть целыми числами.')
    if page < 1 or limit < 1 or limit > max_limit:
        raise ValidationError(f'page >= 1, 1 <= limit <= {max_limit}.')
    total = len(items) if isinstance(items, list) else items.count()
    start = (page - 1) * limit
    return items[start:start + limit], total
