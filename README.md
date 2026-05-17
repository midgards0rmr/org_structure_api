# Organization Structure API

API для работы с организационной структурой компании: подразделениями и сотрудниками.

Проект реализован на Django + Django REST Framework.  
Данные хранятся в PostgreSQL. Запуск выполняется через Docker Compose.

## Возможности

- Создание подразделений.
- Создание сотрудников внутри подразделений.
- Получение подразделения с сотрудниками и дочерним деревом.
- Перемещение подразделения в другое подразделение.
- Удаление подразделения в режимах:
  - `cascade` — удалить подразделение, сотрудников и все дочерние подразделения;
  - `reassign` — удалить подразделение, а сотрудников и дочерние подразделения перенести в другое подразделение.

## Стек

- Python 3.14
- Django
- Django REST Framework
- PostgreSQL
- Docker / Docker Compose
- drf-spectacular для OpenAPI / Swagger
- Django TestCase + mixer для тестов

## Структура проекта

```
src/org_structure_api/

    manage.py

    config/
        settings.py
        urls.py

    organization/
        models.py
        serializers.py
        services.py
        views.py
        urls.py
        enums.py

tests/organization/
    test_create_department_api.py
    test_retrieve_department_api.py
    test_update_department_api.py
    test_create_employee_api.py
    test_delete_department_api.py
```

Основная бизнес-логика вынесена в `organization/services.py`.  
`views.py` отвечает за HTTP-слой и связывает сериализаторы с сервисами.  
`serializers.py` отвечает за валидацию входных данных и формат API-ответов.

## Переменные окружения

Пример находится в `.env.example`.

```env
# DB config
DB_NAME=org_structure_db
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432

# DJANGO config
DJANGO_SECRET_KEY="secret"
```

При запуске через Docker Compose значение `DB_HOST` для Django-контейнера переопределяется на `db`.

## Запуск Docker Compose

Склонировать репозиторий:

```bash
git clone https://github.com/midgards0rmr/org_structure_api.git
cd org_structure_api
```

Создать .env файл:

```bash
cp .env.example .env
```

Запустить проект:

```bash
docker compose up --build
```

После запуска приложение будет доступно по адресу: `http://localhost:8000/`

Swagger UI: `http://localhost:8000/docs/`

OpenAPI schema: `http://localhost:8000/schema/`

Запуск тестов внутри Docker:

```bash
docker compose run --rm app python src/org_structure_api/manage.py test tests
```