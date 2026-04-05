# Домашнее задание: Аутентификация (2 микросервиса)

В проекте реализованы:

- `auth_service` — регистрация и аутентификация пользователя, выдача JWT.
- `posts_service` — приём сообщения от пользователя с проверкой JWT.
- `postgres` — общая база данных для таблиц `users` и `messages`.

## Структура проекта

```
.
├── auth_service
│   ├── Dockerfile
│   ├── main.py
│   └── requirements.txt
├── posts_service
│   ├── Dockerfile
│   ├── main.py
│   └── requirements.txt
├── postman
│   └── auth_posts_collection.json
├── docker-compose.yml
└── README.md
```

## Что реализовано по условиям

### 1) Сервис аутентификации

- Таблица `users`: `id`, `email`, `password`.
- Пароль хранится в виде bcrypt-хэша (через `passlib[bcrypt]`).
- `POST /register`:
   - принимает JSON: `email`, `password`;
   - возвращает `400`, если email невалидный / уже существует / пароль небезопасный;
   - возвращает `201` и пустой ответ, если регистрация успешна.
- `POST /login`:
   - принимает JSON: `email`, `password`;
   - возвращает `401` и пустой ответ при неверном email или пароле;
   - возвращает `200` и JWT-токен при успехе.

JWT содержит:

- `user_id`
- `exp` (срок действия токена)

### 2) Сервис публикации сообщений

- Таблица `messages`: `id`, `user_id`, `time`, `message`.
- `POST /messages`:
   - принимает JSON: `message`;
   - принимает заголовок `Authorization: Bearer <token>`;
   - проверяет подпись и срок действия токена;
   - при успехе сохраняет сообщение в БД и возвращает `201` с пустым телом.

Ошибки:

- `400` и пустой ответ, если подпись токена некорректна.
- `401` и пустой ответ, если срок действия токена истёк.

## Запуск через Docker Compose

Из корня проекта:

```powershell
docker compose up --build
```

Сервисы будут доступны:

- Auth service: `http://localhost:8100`
- Posts service: `http://localhost:8101`
- PostgreSQL: `localhost:5433`

## Проверка в Postman

В папке `postman` есть коллекция `auth_posts_collection.json`.

### 1. Регистрация (позитивный кейс)

- `POST http://localhost:8100/register`
- Body:

```json
{
   "email": "user@example.com",
   "password": "StrongPass123"
}
```

Ожидаемо: `201`, пустое тело.

### 2. Аутентификация (позитивный кейс)

- `POST http://localhost:8100/login`
- Body:

```json
{
   "email": "user@example.com",
   "password": "StrongPass123"
}
```

Ожидаемо: `200` и JSON с `token`.

### 3. Отправка сообщения (позитивный кейс)

- `POST http://localhost:8101/messages`
- Header: `Authorization: Bearer <token>`
- Body:

```json
{
   "message": "Hello from Postman"
}
```

Ожидаемо: `201`, пустое тело.

## Негативные кейсы для демонстрации (по критериям)

В видеодемонстрации должны быть показаны все варианты:

1. Регистрация с уже существующим email → `400`.
2. Регистрация с невалидным email → `400`.
3. Аутентификация с неверным email → `401`.
4. Аутентификация с неверным паролем → `401`.
5. Создание сообщения с токеном с неверной подписью → `400`.
6. Создание сообщения с истёкшим токеном → `401`.

