from aiokafka import AIOKafkaProducer
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.dependencies.user_id import (
    get_current_user_id,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.kafka.producers.sneaker_views import (
    publish_sneaker_viewed,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.dependencies.permissions import (
    check_role_permissions,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.config import settings
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.dependencies.kafka_producer import (
    get_kafka_producer,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.kafka.producers.sneakers import (
    publish_sneaker_created,
    publish_sneaker_updated,
    publish_sneaker_deleted,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.models import db_helper, Sneaker

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.schemas import (
    SneakerCreate,
    SneakerResponse,
    SneakerUpdate,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.sneaker.create import (
    create_sneaker_service,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.sneaker.delete import (
    delete_sneaker_service,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.sneaker.fetch import (
    get_sneaker_service,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.sneaker.update import (
    update_sneaker_service,
)

router = APIRouter(
    prefix=settings.api.build_path(
        settings.api.root,
        settings.api.v1.prefix,
        settings.api.v1.sneakers,
    ),
    tags=["Sneaker"],
)


@router.post(
    "/",
    response_model=SneakerResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=(Depends(check_role_permissions("details.sneaker.create")),),
    summary="Создать кроссовок",
    description=(
        "Создаёт карточку кроссовка и связи с размерами (с количеством на складе), "
        "цветами и материалами. Возвращает созданную запись. "
        "Требуется заголовок X-User-Role; доступ есть только у ролей с соответствующим разрешением."
    ),
    responses={
        status.HTTP_201_CREATED: {
            "description": "Кроссовок успешно создан.",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У текущей роли нет права на создание кроссовка.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Некорректное тело запроса или обязательный заголовок X-User-Role отсутствует или указан неверно."
            ),
        },
    },
)
async def create_sneaker(
        sneaker_create: SneakerCreate,
        session: AsyncSession = Depends(db_helper.session_getter),
        producer: AIOKafkaProducer = Depends(get_kafka_producer),
) -> Sneaker:
    sneaker_data = sneaker_create.model_dump(exclude={"size_ids", "color_ids", "material_ids"})
    sneaker_all_data = sneaker_create.model_dump()

    size_ids = [
        size.model_dump(include={"size_id", "quantity"})
        for size in sneaker_create.size_ids
    ]
    color_ids = sneaker_create.color_ids
    material_ids = sneaker_create.material_ids

    sneaker = await create_sneaker_service(
        session=session,
        sneaker_data=sneaker_data,
        size_ids=size_ids,
        color_ids=color_ids,
        material_ids=material_ids,
    )

    await publish_sneaker_created(
        producer=producer,
        sneaker_id=sneaker.id,
        sneaker_data=sneaker_all_data,
    )
    return sneaker


@router.delete(
    "/{sneaker_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
    dependencies=(Depends(check_role_permissions("details.sneaker.delete")),),
    summary="Удалить кроссовок",
    description=(
        "Удаляет кроссовок по id вместе со связями размеров, цветов и материалов. "
        "Ответ без тела. Требуется заголовок X-User-Role и право на удаление. "
        "Если записи с таким id не было, ответ остаётся успешным."
    ),
    responses={
        status.HTTP_204_NO_CONTENT: {
            "description": "Операция выполнена.",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У текущей роли нет права на удаление кроссовка.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Некорректный формат sneaker_id или ошибка заголовка X-User-Role."
            ),
        },
    },
)
async def delete_sneaker(
        sneaker_id: int,
        session: AsyncSession = Depends(db_helper.session_getter),
        producer: AIOKafkaProducer = Depends(get_kafka_producer),
) -> None:
    await delete_sneaker_service(
        session=session,
        sneaker_id=sneaker_id,
    )

    await publish_sneaker_deleted(producer=producer, sneaker_id=sneaker_id)


@router.patch(
    "/{sneaker_id}",
    response_model=SneakerResponse,
    status_code=status.HTTP_200_OK,
    dependencies=(Depends(check_role_permissions("details.sneaker.update")),),
    summary="Обновить кроссовок",
    description=(
        "Частично обновляет поля кроссовка по id: в теле передаются только изменяемые значения. "
        "Возвращает актуальную запись. Нужны заголовок X-User-Role и право на изменение. "
        "Если кроссовок отсутствует, запрос отклоняется. "
        "При конфликте уникальности данных сохранение невозможно."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Данные кроссовка обновлены.",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У текущей роли нет права на изменение кроссовка.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": "Кроссовок с указанным id не найден.",
        },
        status.HTTP_409_CONFLICT: {
            "description": (
                "Конфликт уникальности: такие значения полей уже заняты другой записью."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Некорректное тело запроса, sneaker_id или заголовок X-User-Role."
            ),
        },
    },
)
async def update_sneaker(
        sneaker_id: int,
        sneaker_update: SneakerUpdate,
        session: AsyncSession = Depends(db_helper.session_getter),
        producer: AIOKafkaProducer = Depends(get_kafka_producer),
) -> Sneaker:
    sneaker_data = sneaker_update.model_dump(exclude_unset=True)

    sneaker = await update_sneaker_service(
        session=session,
        sneaker_id=sneaker_id,
        sneaker_data=sneaker_data,
    )

    await publish_sneaker_updated(
        producer=producer,
        sneaker_id=sneaker_id,
        sneaker_data=sneaker_data,
    )
    return sneaker


@router.get(
    "/{sneaker_id}",
    response_model=SneakerResponse,
    status_code=status.HTTP_200_OK,
    summary="Получить кроссовок по id",
    description=(
        "Возвращает карточку кроссовка с брендом, страной и связями размеров, цветов и материалов. "
        "В выдачу попадают только активные позиции: при отсутствии записи или если карточка неактивна, "
        "возвращается ошибка. Проверка роли не выполняется. "
        "Необязательный заголовок X-User-Id используется, чтобы учитывать просмотр данной модели этим пользователем."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Данные кроссовка получены.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": (
                "Кроссовок не найден: нет записи с таким id или карточка не попадает в выдачу (неактивна)."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Некорректный формат sneaker_id.",
        },
    },
)
async def get_sneaker(
        sneaker_id: int,
        session: AsyncSession = Depends(db_helper.session_getter),
        producer: AIOKafkaProducer = Depends(get_kafka_producer),
        user_id: int | None = Depends(get_current_user_id),
) -> Sneaker:
    sneaker = await get_sneaker_service(
        session=session,
        sneaker_id=sneaker_id,
    )

    if user_id is not None:
        await publish_sneaker_viewed(
            producer=producer,
            sneaker_id=sneaker_id,
            user_id=user_id,
        )
    return sneaker
