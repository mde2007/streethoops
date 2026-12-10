from rest_framework import serializers


class PhotoSerializer(serializers.Serializer):
    """Загрузка фото: только jpg/png, до 5 МБ."""
    file = serializers.ImageField()

    def validate_file(self, f):
        if f.size > 5 * 1024 * 1024:
            raise serializers.ValidationError('Файл больше 5 МБ.')
        if not f.name.lower().endswith(('.jpg', '.jpeg', '.png')):
            raise serializers.ValidationError('Допустимы только jpg и png.')
        return f
