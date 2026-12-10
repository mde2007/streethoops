# StreetHoops Frontend

Клиентская часть проекта на React + TypeScript + Vite. Использует существующий Django REST API из `../backend`.

## Запуск

1. Установить Node.js 20 LTS или новее.
2. В первом терминале запустить backend из папки `backend` (см. корневой README проекта):
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py runserver
   ```
   Для Django нужна настроенная PostgreSQL БД `streethoops` и переменные подключения, если используются нестандартные параметры.
3. Во втором терминале:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
4. Открыть адрес, который покажет Vite, обычно `http://localhost:5173`.

Vite проксирует `/v1` и `/media` на `http://127.0.0.1:8000`, поэтому отдельная настройка CORS для локальной разработки не нужна.

## Сборка

```bash
npm run build
npm run preview
```

## Реализовано

- адаптивная навигация по разделам «Площадки», «Тренеры», «Профиль»;
- получение площадок через `GET /v1/courts`;
- фильтрация по покрытию, освещению и платности;
- карта Leaflet с маркерами OpenStreetMap;
- регистрация и вход через существующие JWT endpoints;
- отметка игрока через `POST /v1/courts/{id}/checkins`;
- каталог тренеров, фильтрация и сортировка;
- создание профиля тренера;
- просмотр данных пользователя и его отметок.

Токен хранится в `sessionStorage` и удаляется при выходе. Для production-развёртывания следует дополнительно настроить HTTPS, безопасное хранение токена и адрес API.
