# Методические указания по выполнению лабораторной работы №3

## Тема: Разработка REST API веб-сервиса для интернет-магазина на FastAPI

### Оглавление

1. [Введение](#1-введение)
2. [Что такое API и REST](#2-что-такое-api-и-rest)
3. [Чистая архитектура](#3-чистая-архитектура)
4. [Git Flow](#4-git-flow)
5. [Создание базового API](#5-создание-базового-api)
   - [Настройка окружения](#51-настройка-окружения)
   - [Модели и миграции](#52-модели-и-миграции)
   - [Singleton и бизнес-логика](#53-singleton-и-бизнес-логика)
   - [Сериализация и десериализация данных](#54-сериализация-и-десериализация-данных)
   - [Репозиторий и обработчики](#55-репозиторий-и-обработчики)
   - [Регистрация пользователя](#56-регистрация-пользователя)
6. [Добавление изображения и видео](#6-добавление-изображения-и-видео)
7. [Лента и сериализация связанных данных](#7-лента-и-сериализация-связанных-данных)
8. [Итоговая структура проекта](#8-итоговая-структура-проекта)

---

## 1. Введение

В предыдущих работах мы подключили PostgreSQL и вывели данные на HTML-страницы. Теперь реализуем **REST API**, которым в следующих работах воспользуется клиентское приложение. В учебном примере услуга — карточка товара интернет-магазина. Два поля предметной области — цена в целых рублях и количество единиц на складе.

#### На практике же вы выбираете свою тему!!!

В примерах используются условные имена моделей, модулей и маршрутов интернет-магазина. Подставьте названия из своей предметной области и примените изменения к своему проекту.

В ЛР3 текущий пользователь задаётся константой через singleton. Для входа и выхода оставляем заглушки.

---

## 2. Что такое API и REST

### 2.1 API (Application Programming Interface)
**API** — это набор правил и инструментов для взаимодействия программных компонентов. В контексте веб-разработки, API определяет способ, которым клиентские приложения могут взаимодействовать с сервером.

### 2.2 REST (Representational State Transfer)
**REST** — архитектурный стиль для распределенных систем, основанный на следующих принципах:

1. **Клиент-серверная архитектура** — разделение клиента и сервера
2. **Отсутствие состояния** — каждый запрос содержит всю необходимую информацию
3. **Кэширование** — ответы могут быть кэшированы
4. **Единообразие интерфейса** — стандартные HTTP-методы и форматы данных
5. **Слоистая система** — система может состоять из нескольких слоев

---
### 2.3 HTTP-методы в REST API:

| Метод   | Описание                     | Пример использования           |
|---------|------------------------------|--------------------------------|
| **GET**    | Получение ресурса            | `GET /api/products`            |
| **POST**   | Создание нового ресурса      | `POST /api/products`           |
| **PUT**    | Полное обновление ресурса    | `PUT /api/products/1`          |
| **DELETE** | Удаление ресурса             | `DELETE /api/products/1`       |
| **PATCH**  | Частичное обновление ресурса | `PATCH /api/products/1`        |

---

### 2.4 Форматы данных
В REST API данные передаются в формате **JSON** (JavaScript Object Notation):

```json
{
  "id": 1,
  "name": "Ноутбук ASUS VivoBook",
  "price": 54999,
  "category": "Электроника",
  "inStock": true
}
```

---

## 3. Чистая архитектура

По мере развития продукта меняются требования, способы хранения данных и интерфейсы. Чистая архитектура упрощает сопровождение на всём жизненном цикле продукта. Разделение ответственности помогает локализовать изменения и проверить их по отдельности. Например, правило публикации карточки можно изменить в сервисе, а реализацию загрузки файлов — в адаптере хранилища.

Веб-сервис разделён на слои. Схема показывает, как обрабатывается HTTP-запрос к каталогу.

```text
                   HTTP-запрос
                       │
┌──────────────────────▼──────────────────────┐
│              Роутер (APIRouter)             │◄──► Схемы Pydantic
│       @product_router.get("/products")      │     Валидация запроса и сериализация ответа
└──────────────────────┬──────────────────────┘
                       │
┌──────────────────────▼──────────────────────┐
│           Сервис (ProductService)           │ ← Бизнес-правила и статусы
└──────────────────────┬──────────────────────┘
                       │
┌──────────────────────▼──────────────────────┐
│       Репозиторий (ProductRepository)       │ ← Запросы к PostgreSQL
└──────────────────────┬──────────────────────┘
                       │
┌──────────────────────▼──────────────────────┐
│              Модели SQLAlchemy              │ ← Таблицы products, users и likes
└─────────────────────────────────────────────┘
```

- **Роутер** принимает HTTP-запрос, проверяет входные данные через Pydantic и переводит результат сервиса в HTTP-ответ.
- **Сервис** отвечает за бизнес-правила. Например, при публикации он находит черновик создателя и переводит его в статус `formed`.
- **Репозиторий и адаптер хранилища** выполняют технические операции. Репозиторий строит запросы SQLAlchemy, а адаптер загружает файлы в SILO.

Главное правило — зависимости направлены к бизнес-логике. В примерах ЛР3 сервис напрямую использует репозиторий SQLAlchemy. При более строгом разделении сервис зависит от интерфейса репозитория, а конкретную реализацию подставляет внешняя конфигурация приложения. Тогда бизнес-правила можно проверить с тестовым репозиторием без PostgreSQL.

---

## 4. Git Flow

Git Flow задаёт роли веток. В классическом варианте `main` хранит стабильные версии, `develop` объединяет разработки, а ветки `feature/...` выделяют отдельные задачи. Для лабораторных работ используем упрощённую схему. Каждая работа получает собственную ветку с названием по предметной области и начинается от готовой предыдущей работы.

Сравнение соседних веток показывает вклад каждой лабораторной и помогает найти этап, на котором появилась ошибка.

Подставьте в команды название своей ветки ЛР2 и выбранное название ветки ЛР3.

```bash
git switch "<ветка ЛР2>"
git switch -c "<ветка ЛР3>"
```

### 4.1. Сообщения коммитов

Предлагаем начинать сообщение коммита с отметки о типе изменения, а дальше коротко указывать, что именно изменилось. Такой формат помогает просматривать историю в `git log --oneline`.

| Отметка | Когда использовать | Пример сообщения |
|---------|-------------------|------------------|
| `(+)` | Добавление новой возможности | `(+) Add catalog REST routes` |
| `(*)` | Исправление ошибки или изменение существующего поведения | `(*) Fix product price filtering` |
| `(~)` | Рефакторинг с сохранением поведения | `(~) Move product queries to the repository` |
| `(-)` | Удаление возможности или устаревшего кода | `(-) Remove the obsolete catalog route` |

Объединяйте в коммите изменения, связанные одной задачей. Параметр `-p` позволяет выбрать фрагменты изменений в отслеживаемых файлах. Новые файлы добавляйте через `git add <путь>`.

```bash
git status
git add -p
git commit -m "(+) Add catalog REST routes"
git push -u origin "<ветка ЛР3>"
```

Для показа используйте ветку ЛР3, а для следующей лабораторной создайте ветку от её завершённого состояния.

---

## 5. Создание базового API

Обычные поля передаём в JSON, границы фильтра — в строке запроса, изображение и видео — в форме `multipart/form-data`. Все маршруты веб-сервиса начинаются с `/api`.

### 5.1. Настройка окружения

В корне проекта добавьте сервис `silo` в раздел `services` файла `docker-compose.yml`. В верхнеуровневый раздел `volumes` добавьте том `silo-data`.

```yaml
services:
  silo:
    image: docker.io/pgsty/silo:RELEASE.2026-12-07T07-00-00Z
    command: ["server", "--config", "/etc/silo/server.yaml"]
    ports:
      - "127.0.0.1:9000:9000"
      - "127.0.0.1:9001:9001"
    volumes:
      - silo-data:/data
      - ./silo.local.yaml:/etc/silo/server.yaml:ro

volumes:
  silo-data:
```

Для локального стенда создайте рядом с `docker-compose.yml` файл `silo.local.yaml`. Храните этот файл с учётными данными вне Git.

```yaml
version: v2
address: ":9000"
console-address: ":9001"
rootUser: "silo-lab"
rootPassword: "silo-lab-demo-password"
pools:
  - args: ["/data"]
```

Запустите PostgreSQL, SILO и Adminer. После запуска создайте учебный бакет `media` и разрешите скачивание его объектов по прямым ссылкам. Команды `mcli` выполняются внутри контейнера SILO.

```bash
docker compose up -d postgres silo adminer
docker compose ps
docker compose exec silo silo healthcheck ready
docker compose exec silo mcli alias set lab http://127.0.0.1:9000 silo-lab silo-lab-demo-password
docker compose exec silo mcli mb --ignore-existing lab/media
docker compose exec silo mcli anonymous set download lab/media
```

| Компонент | Адрес в примере |
|-----------|-----------------|
| PostgreSQL | `localhost:5432` |
| API SILO (S3) | `http://127.0.0.1:9000` |
| Консоль SILO | `http://127.0.0.1:9001` |
| Adminer | `http://localhost:8081` |
| FastAPI | `http://127.0.0.1:8002` |

В `app/requirements.txt` добавьте `boto3` для запросов к S3 API. В `app/.env.example` укажите следующие параметры хранилища и перенесите их в `app/.env`. Параметры PostgreSQL согласуйте с `docker-compose.yml`.

```dotenv
SILO_ENDPOINT=http://127.0.0.1:9000
SILO_ACCESS_KEY=silo-lab
SILO_SECRET_KEY=silo-lab-demo-password
SILO_BUCKET=media
```

В классе `Settings` в `app/core/config.py` используйте эти поля для конфигурации хранилища:

```python
SILO_ENDPOINT: str
SILO_ACCESS_KEY: str
SILO_SECRET_KEY: str
SILO_BUCKET: str = "media"
```

Из каталога `app` выполните:

```bash
cd app
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
test -f .env || cp .env.example .env
alembic upgrade head
python main.py
```

Актуальную схему можно проверить командой `alembic current` из каталога `app`. FastAPI запускается из `main.py`, а `api/api_router.py` добавляет общий префикс:

```python
api_router = APIRouter(prefix="/api")
api_router.include_router(product_router)
api_router.include_router(user_router)
```

Для примеров создайте в Postman коллекцию и добавьте переменную `base_url` со значением `http://127.0.0.1:8002`. После реализации обработчика добавляйте в коллекцию соответствующий запрос. Для запросов с JSON выбирайте **Body → raw → JSON**.

### 5.2. Модели и миграции

Модели SQLAlchemy описывают таблицы, ключи и связи. В `alembic/env.py` метаданные `Base.metadata` используются для сравнения моделей со схемой PostgreSQL.

| Таблица | Поля |
|---------|------|
| `users` | `id`, уникальное `username`, `created_at` |
| `products` | `id`, `name`, `image_url`, `video_url`, `description`, `price`, `stock_quantity`, `status`, `creator_id`, `formed_at`, `created_at` |
| `likes` | `id` — первичный ключ, `user_id` и `product_id` — внешние ключи, `created_at` — время создания. Пара `(user_id, product_id)` уникальна |

Связь `products.creator_id → users.id` задаёт владельца. Внешние ключи `likes.user_id → users.id` и `likes.product_id → products.id` связывают лайк с пользователем и карточкой. Ограничение `UNIQUE (user_id, product_id)` допускает один лайк пользователя на карточку.

В `app/models/like.py` опишите модель:

```python
from sqlalchemy import Column, DateTime, ForeignKey, Integer, UniqueConstraint, func

from db.base import Base


class Like(Base):
    __tablename__ = "likes"
    __table_args__ = (
        UniqueConstraint("user_id", "product_id", name="uq_likes_user_product"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
```

Пример миграции ниже рассчитан на схему, в которой уже созданы таблицы `users`, `products` и `likes` с указанными столбцами и внешними ключами. Если таблиц или полей пока нет, добавьте их в миграцию по моделям SQLAlchemy.

1. Перед добавлением ограничения уникальности проверьте дубликаты запросом `SELECT user_id, product_id, COUNT(*) FROM likes GROUP BY user_id, product_id HAVING COUNT(*) > 1`. При наличии дубликатов сохраните по одной записи на пару.
2. Добавьте ограничение `uq_likes_user_product` на пару внешних ключей. Первичным ключом остаётся `likes.id`.
3. Оставьте `description`, цену, остаток и `formed_at` допускающими `NULL` в черновике. Ограничение для описания будет действовать в схеме публикации.

Создайте ревизию командой `alembic revision -m "update product and like schema"`. В примере для PostgreSQL после проверки данных метод `upgrade()` выглядит так:

```python
from alembic import op


def upgrade() -> None:
    op.create_unique_constraint("uq_likes_user_product", "likes", ["user_id", "product_id"])
```

В `downgrade()` удалите ограничение через `op.drop_constraint("uq_likes_user_product", "likes", type_="unique")`. Примените ревизию через `alembic upgrade head`.

### 5.3. Singleton и бизнес-логика

**Singleton («Одиночка»)** — порождающий паттерн проектирования. Он гарантирует, что в приложении используется один экземпляр класса, и предоставляет общую точку доступа к нему. В `app/core/singleton.py` таким классом является `Creator`. Его идентификатор соответствует записи учебного пользователя в PostgreSQL.

```python
class Creator:
    _instance: "Creator | None" = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._id = 1
        return cls._instance

    @property
    def id(self) -> int:
        return self._id


def get_creator() -> Creator:
    return Creator()
```

Функция `get_creator()` возвращает единственный экземпляр `Creator`. Зарегистрируйте первого пользователя и проверьте его `id` перед созданием карточки. Если база уже заполнена, установите в singleton ID существующей учебной записи.

Учебный singleton позволяет заранее отделить определение текущего пользователя от бизнес-логики. Обработчики получают фиксированный ID через `get_creator()` и передают его сервисам аргументом. Когда появится аутентификация, обработчики смогут получать ID пользователя из сессии каждого запроса. Для этого достаточно заменить источник идентификатора, сохранив интерфейсы сервисов и их бизнес-правила.

### Бизнес-правила

- Список и лента возвращают карточки со статусом `formed`.
- Создание даёт статус `draft`. Создатель определяется вызовом `get_creator().id`.
- Получение черновика выполняется без ID карточки. Сервис ищет запись по создателю и статусу.
- Публикация изменяет `draft` на `formed`, заполняет описание, цену, остаток и `formed_at`.
- Удаление выполняется для своей карточки и переводит её в `deleted`. Строка остаётся в PostgreSQL.
- Лайк устанавливается и отменяется от имени текущего пользователя. Один пользователь может поставить один лайк на опубликованную карточку.

### 5.4. Сериализация и десериализация данных

Во входных схемах описываем поля, которые меняет клиент. В выходных — поля, которые можно возвращать. `from_attributes=True` позволяет Pydantic читать атрибуты объекта SQLAlchemy.

```python
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class ProductPublish(BaseModel):
    description: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]
    price: int = Field(ge=0)
    stock_quantity: int = Field(ge=0)


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    image_url: str | None
    video_url: str | None
    description: str | None
    price: int | None
    stock_quantity: int | None
    status: str
    creator_id: int
    formed_at: datetime | None
    created_at: datetime


class ProductLike(BaseModel):
    action: Literal[0, 1]
```

Например, для публикации клиент передаёт только описание, цену и остаток:

```json
{
  "description": "Настольная лампа с регулируемым наклоном",
  "price": 300,
  "stock_quantity": 12
}
```

### 5.5. Репозиторий и обработчики

Репозиторий `ProductRepository` строит запросы через SQLAlchemy. При чтении списка добавляем границы к фильтру опубликованных карточек по цене в рублях:

```python
async def get_formed_with_filters(
    self, filter_min: int | None, filter_max: int | None
) -> list[Product]:
    stmt = select(Product).where(Product.status == "formed")

    if filter_min is not None:
        stmt = stmt.where(Product.price >= filter_min)
    if filter_max is not None:
        stmt = stmt.where(Product.price <= filter_max)

    result = await self.db.execute(stmt)
    return list(result.scalars().all())
```

В роутере зависимость `get_product_service` получает `AsyncSession` через `Depends(get_db)`. Сервис работает с репозиторием и фиксирует транзакции. Для черновика используем `ProductOut` и ID из singleton:

```python
@product_router.get("/products/draft", response_model=ProductOut)
async def get_draft(service: ProductServiceDep):
    product = await service.get_draft(get_creator().id)
    if product is None:
        raise HTTPException(status_code=404, detail="Черновик не найден")
    return product
```

**Получение черновика в Postman**

Отправьте `GET {{base_url}}/api/products/draft` без тела и параметров. На пустой базе ожидается `404 Not Found`. После создания карточки из раздела 6.4 повторите запрос. Ожидается `200 OK`, тот же `id`, что и при создании, и статус `draft`.

В `publish()` сервис ищет черновик по этому же ID, записывает поля из `ProductPublish`, присваивает `status = "formed"` и `formed_at = datetime.now(timezone.utc)`, затем вызывает `commit()`. Обработчик возвращает `404`, если черновика нет.

```python
@product_router.put("/products/draft/publish", response_model=ProductOut)
async def publish_product(service: ProductServiceDep, payload: ProductPublish):
    product = await service.publish(payload, get_creator().id)
    if product is None:
        raise HTTPException(status_code=404, detail="Черновик не найден")
    return product
```

**Публикация в Postman**

Когда у создателя есть черновик, отправьте `PUT {{base_url}}/api/products/draft/publish`. В **Body → raw → JSON** вставьте тело из раздела 5.4 с полями `description`, `price` и `stock_quantity`. Ожидается `200 OK`, прежний `id` карточки, статус `formed` и заполненное поле `formed_at`. Повторный запрос черновика вернёт `404 Not Found`.

В `delete()` запрос `get_owned()` ограничиваем условиями `Product.id == product_id`, `Product.creator_id == creator_id` и `Product.status != "deleted"`. Сервис присваивает `status = "deleted"` и фиксирует транзакцию. Для ответа об успешном удалении можно использовать `204 No Content`.

```python
@product_router.delete("/products/{product_id}", status_code=204)
async def delete_product(service: ProductServiceDep, product_id: int):
    product = await service.delete(product_id, get_creator().id)
    if product is None:
        raise HTTPException(status_code=404, detail="Карточка не найдена")
```

**Мягкое удаление в Postman**

После проверок каталога, ленты и лайка отправьте `DELETE {{base_url}}/api/products/{{product_id}}` для своей карточки. Тело запроса оставьте пустым. Ожидается `204 No Content`. Повторите запрос каталога из раздела 7.1 и убедитесь, что удалённой карточки в выдаче больше нет.

### 5.6. Регистрация пользователя

`POST /api/auth/register` принимает `UserCreate` с именем пользователя и паролем:

```python
class UserCreate(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(max_length=255)
```

В `UserService.create` создайте пользователя по входным данным, добавьте его через репозиторий и выполните `commit()`. Повтор имени ограничивает уникальный ключ в БД. Для ответа `409 Conflict` обработайте нарушение уникальности имени и откатите транзакцию.

Обработчик регистрации вызывает `service.create(payload)` и возвращает `201 Created` со схемой `UserOut`, которая содержит `id` и `username`. При регистрации второго пользователя выберите другое имя. В обработчиках `POST /api/auth/login` и `POST /api/auth/logout` оставьте `pass`.

**Регистрация, вход и выход в Postman**

Отправьте `POST {{base_url}}/api/auth/register` с JSON:

```json
{
  "username": "shop_student",
  "password": "demo-password"
}
```

Для нового имени ожидается `201 Created` с полями `id` и `username`. Если это первый пользователь на учебном стенде, сверьте выданный `id` с ID создателя из раздела 5.3.

Отправьте `POST {{base_url}}/api/auth/login` и `POST {{base_url}}/api/auth/logout` без тела. Обе заглушки вернут `200 OK` с телом `null`.

---

## 6. Добавление изображения и видео

### 6.1. Постановка задачи

При добавлении новой карточки клиент отправляет имя, изображение и короткое видео. Файлы сохраняются в **SILO**, а в PostgreSQL записываются ссылки с именами объектов. Генерируем имя на сервере из UUID и разрешённого расширения.

### 6.2. Функция добавления файла

В `app/storage/silo.py` создадим клиент S3. Параметр `endpoint_url` направляет запросы в SILO. При адресации `path` имя бакета входит в путь URL.

```python
import boto3
from botocore.config import Config

from core.config import settings


silo_client = boto3.client(
    "s3",
    endpoint_url=settings.SILO_ENDPOINT,
    aws_access_key_id=settings.SILO_ACCESS_KEY,
    aws_secret_access_key=settings.SILO_SECRET_KEY,
    region_name="us-east-1",
    config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
)
```

В `app/storage/service.py` используем клиент для загрузки. Синхронный вызов `put_object` выполняем в пуле потоков.

```python
from pathlib import PurePath
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from core.config import settings
from storage.silo import silo_client


async def upload_file(
    file: UploadFile, folder: str, extensions: set[str]
) -> str:
    extension = PurePath(file.filename or "").suffix.lower()
    if extension not in extensions:
        raise HTTPException(status_code=422, detail="Недопустимое расширение файла")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=422, detail="Пустой файл")

    object_name = f"{folder}/{uuid4().hex}{extension}"
    await run_in_threadpool(
        silo_client.put_object,
        Bucket=settings.SILO_BUCKET,
        Key=object_name,
        Body=data,
        ContentType=file.content_type or "application/octet-stream",
    )
    endpoint = settings.SILO_ENDPOINT.rstrip("/")
    return f"{endpoint}/{settings.SILO_BUCKET}/{object_name}"
```

### 6.3. Изменение API

Объявим файлы обязательными в форме. После загрузки передадим в сервис ссылки на объекты SILO.

```python
@product_router.post("/products", response_model=ProductOut, status_code=201)
async def create_product(
    service: ProductServiceDep,
    name: Annotated[str, Form(min_length=1, max_length=100)],
    image: Annotated[UploadFile, File()],
    video: Annotated[UploadFile, File()],
):
    creator_id = get_creator().id
    if await service.get_draft(creator_id) is not None:
        raise HTTPException(status_code=409, detail="Черновик уже существует")

    image_url = await upload_file(image, "products/images", {".png", ".jpg", ".jpeg"})
    video_url = await upload_file(video, "products/videos", {".mp4"})
    return await service.create(ProductCreate(name=name), creator_id, image_url, video_url)
```

Метод `ProductService.create` записывает название, ссылки, `creator_id` и статус `draft`. Если загрузка второго файла или запись в БД завершается ошибкой, удалите объекты, созданные этим запросом, через `silo_client.delete_object(Bucket=settings.SILO_BUCKET, Key=object_name)`. Для `Key` используйте имя объекта, например `products/images/<uuid>.jpg`.

### 6.4. Проверка загрузки

Отправьте `POST {{base_url}}/api/products` после регистрации учебного создателя. В Postman выберите **Body → form-data**. В поле `name` типа **Text** введите «Настольная лампа». Для `image` и `video` выберите тип **File** и приложите изображение PNG или JPEG и короткое видео MP4.

Ожидается `201 Created` со статусом `draft` и полями `image_url` и `video_url`. Сохраните `id` из ответа в переменной коллекции `product_id` и проверьте, что оба объекта появились в бакете `media`. Затем выполните запросы получения и публикации черновика из раздела 5.5.

---

## 7. Лента и сериализация связанных данных

### 7.1. Что возвращаем клиенту

Плитке нужен признак владельца, а ленте — признак лайка текущего пользователя. Используем булевы поля `is_owner` и `is_liked` с двумя состояниями. Общее число лайков вычисляем по таблице `likes`.

```python
class ProductListItem(ProductOut):
    is_owner: bool = False
    is_liked: bool = False
    likes_count: int = 0


class ProductListResponse(BaseModel):
    products: list[ProductListItem]
```

`ProductListResponse` сериализует вложенный список карточек. В `ProductRepository` добавьте в выборку две коррелированные операции по текущей карточке и передайте ID из singleton через сервис:

```python
likes_count = (
    select(func.count(Like.id))
    .select_from(Like)
    .where(Like.product_id == Product.id)
    .correlate(Product)
    .scalar_subquery()
)
is_liked = (
    exists()
    .where(Like.product_id == Product.id, Like.user_id == user_id)
    .correlate(Product)
)
stmt = select(Product, likes_count, is_liked).where(Product.status == "formed")
```

Примените границы фильтра так же, как в разделе 5.5. Для выборки карточки в ленте примените порядок из раздела 7.2. При разборе результата сохраните `likes_count` и `is_liked` в атрибуты ORM-объекта. В роутере вычислите владельца:

```python
def to_list_item(product: Product, creator_id: int) -> ProductListItem:
    item = ProductListItem.model_validate(product)
    item.is_owner = product.creator_id == creator_id
    return item
```

Для `GET /api/products` укажите `response_model=ProductListResponse`:

```python
@product_router.get("/products", response_model=ProductListResponse)
async def get_products(
    service: ProductServiceDep,
    filter_min: int | None = None,
    filter_max: int | None = None,
):
    creator_id = get_creator().id
    products = await service.get_all(filter_min, filter_max, creator_id)
    return ProductListResponse(products=[to_list_item(product, creator_id) for product in products])
```

**Фильтрация каталога в Postman**

После публикации товара с ценой 300 рублей отправьте `GET {{base_url}}/api/products?filter_min=200&filter_max=400` без тела. В Postman эти границы можно заполнить во вкладке **Params**. Ожидается `200 OK` с массивом `products`, в котором есть опубликованная карточка с ценой 300 рублей. Установите `filter_min=301` и проверьте, что эта карточка исчезла из выдачи.

### 7.2. Получение первой и следующей карточки

Маршрут `GET /api/products/feed` принимает необязательный `product_id` и булев параметр `next`. Без ID он возвращает первую опубликованную карточку. С ID и `next=true` он возвращает следующую карточку, а на последней переходит к первой. Если передан только ID, маршрут возвращает указанную опубликованную карточку. Результат сериализуется схемой `ProductListItem`. Для пустой ленты или недоступной карточки верните `404 Not Found`.

Передайте `get_creator().id` через сервис в репозиторий для вычисления лайка. В `get_by_id` отберите карточку по `Product.id == product_id` и статусу `formed`. В `get_next_by_id` примените следующий порядок к выборке опубликованных карточек:

```python
order = (Product.id,) if product_id is None else (Product.id <= product_id, Product.id)
stmt = stmt.order_by(*order).limit(1)
```

При переходе этот порядок сначала ставит карточки с ID больше текущего. Внутри каждой группы карточки идут по возрастанию ID.

**Переход по ленте в Postman**

1. Подготовьте минимум две опубликованные карточки. Для второй карточки повторите создание и публикацию, сохранив нужный для проверки лайка и удаления `product_id`.
2. Отправьте `GET {{base_url}}/api/products/feed` без тела. Ожидается `200 OK` с первой опубликованной карточкой. Запишите её `id` в переменную коллекции `feed_product_id`.
3. Отправьте `GET {{base_url}}/api/products/feed?product_id={{feed_product_id}}&next=true`. Ожидается `200 OK` со следующей опубликованной карточкой. Если в `feed_product_id` подставить ID последней карточки, запрос вернёт первую.

### 7.3. Добавление и отмена лайка

`POST /api/products/{product_id}/like` принимает `{"action": 1}` для установки лайка и `{"action": 0}` для отмены. `product_id` в URL — идентификатор карточки. Обработчик получает ID пользователя через singleton и вызывает `service.like()` или `service.unlike()`. Перед изменением проверьте, что карточка опубликована. При её отсутствии верните `404`.

Для установки лайка PostgreSQL сам генерирует `likes.id`. Используем ограничение `uq_likes_user_product`, чтобы повторный или одновременный запрос вернул идентификатор уже существующего лайка. В `app/repositories/like_repo.py` добавьте метод:

```python
from sqlalchemy.dialects.postgresql import insert


async def add(self, user_id: int, product_id: int) -> Like:
    stmt = insert(Like).values(user_id=user_id, product_id=product_id)
    stmt = stmt.on_conflict_do_update(
        constraint="uq_likes_user_product",
        set_={"product_id": stmt.excluded.product_id},
    ).returning(Like)
    result = await self.db.execute(stmt)
    return result.scalar_one()
```

В `service.like()` после проверки карточки вызовите `add(user_id, product_id)` и выполните `commit()`. При отмене удалите запись по обоим внешним ключам, чтобы запрос был ограничен лайком текущего пользователя:

```python
from sqlalchemy import delete


async def delete_for_user(self, user_id: int, product_id: int) -> None:
    stmt = delete(Like).where(Like.user_id == user_id, Like.product_id == product_id)
    await self.db.execute(stmt)
```

В `service.unlike()` после проверки карточки вызовите `delete_for_user(user_id, product_id)` и выполните `commit()`. Для установки верните `200 OK` с полями `id`, `user_id`, `product_id` и `created_at`. `id` в ответе — идентификатор лайка. Для отмены верните `204 No Content`, в том числе при повторном запросе отмены.

В `app/schemas/product.py` добавьте выходную схему:

```python
class LikeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    product_id: int
    created_at: datetime
```

Для обоих методов сервиса поднимите `HTTPException(404)` в обработчике, если карточка не опубликована. Пусть `like()` возвращает объект `Like` или `None`, а `unlike()` — `True`, если карточка опубликована, и `False`, если карточка недоступна.

```python
from fastapi import Response


@product_router.post(
    "/products/{product_id}/like",
    response_model=LikeOut,
    responses={204: {"description": "Лайк отменён"}},
)
async def like_product(service: ProductServiceDep, product_id: int, payload: ProductLike):
    user_id = get_creator().id
    if payload.action == 1:
        like = await service.like(user_id, product_id)
        if like is not None:
            return like
    elif await service.unlike(user_id, product_id):
        return Response(status_code=204)
    raise HTTPException(status_code=404, detail="Карточка не найдена")
```

**Установка и отмена лайка в Postman**

Для опубликованной карточки отправьте `POST {{base_url}}/api/products/{{product_id}}/like` с JSON `{"action": 1}`. Ожидается `200 OK` с отдельным `id` лайка и идентификаторами `user_id` и `product_id`. Повторите запрос и проверьте, что `id` лайка остался прежним.

Получите эту карточку через `GET {{base_url}}/api/products/feed?product_id={{product_id}}` и запомните счётчик лайков. Затем повторите `POST {{base_url}}/api/products/{{product_id}}/like` с JSON `{"action": 0}`. Ожидается `204 No Content`. Повторный запрос карточки покажет, что счётчик уменьшился на единицу.

---

## 8. Итоговая структура проекта

```text
.
├── README.md
├── docker-compose.yml
├── silo.local.yaml
└── app/
    ├── .env.example
    ├── alembic/versions/
    ├── api/
    │   ├── api_router.py
    │   └── v1/
    │       ├── product_router.py
    │       └── user_router.py
    ├── core/
    │   ├── config.py
    │   └── singleton.py
    ├── db/
    ├── models/
    ├── repositories/
    ├── schemas/
    ├── services/
    ├── storage/
    │   ├── service.py
    │   └── silo.py
    ├── main.py
    └── requirements.txt
```

### Результат выполненной работы

1. Собран REST API интернет-магазина на FastAPI. Роутеры принимают запросы, схемы Pydantic проверяют данные, сервисы выполняют бизнес-правила, а репозитории обращаются к PostgreSQL через SQLAlchemy.
2. Реализован жизненный цикл карточки товара. API создаёт и получает черновик, публикует его и выполняет мягкое удаление. Изображение и видео загружаются в SILO, ссылки сохраняются в PostgreSQL.
3. Реализованы фильтрация каталога по цене, выдача первой и следующей карточек ленты, установка и отмена лайка. В ответах каталога и ленты вычисляются признаки владения и лайка.
4. Создатель определяется через singleton. Регистрация принимает имя пользователя и пароль, а маршруты входа и выхода объявлены как заглушки.
