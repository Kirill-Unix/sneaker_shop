from aiokafka import AIOKafkaProducer
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.config import settings

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.dependencies.kafka_producer import (
    get_kafka_producer,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.kafka.producers.sneaker_sizes import (
    publish_sneaker_sizes_created,
    publish_sneaker_size_updated,
    publish_sneaker_sizes_deleted,
)

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.schemas import (
    SneakerSizesCreate,
    SneakerSizeResponse,
    SneakerSizeUpdate,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.dependencies.permissions import (
    check_role_permissions,
)

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.models import (
    SneakerSizeAssociation,
    db_helper,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.sneaker_association.delete import (
    delete_sneaker_associations_service,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.sneaker_association.fetch import (
    get_sneaker_associations_service,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.sneaker_size.create import (
    add_sizes_to_sneaker_service,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.sneaker_size.update import (
    update_sneaker_size_quantity_service,
)

router = APIRouter(
    prefix=settings.api.build_path(
        settings.api.root,
        settings.api.v1.prefix,
        settings.api.v1.sneakers,
    ),
    tags=["Sneaker Sizes"],
)


@router.post(
    "/{sneaker_id}/sizes",
    response_model=list[SneakerSizeResponse],
    status_code=status.HTTP_201_CREATED,
    dependencies=(Depends(check_role_permissions("details.sneaker.size.create")),),
    summary="Добавить размеры к кроссовку",
    description=(
        "Создаёт связи кроссовка с размерами и количеством на складе по каждому размеру. "
        "Возвращает созданные строки связей. Пустой список размеров в теле даёт пустой ответ. "
        "Нужны X-User-Role и право на добавление. "
        "Повтор того же размера для этой модели или иной конфликт уникальности приводит к отказу."
    ),
    responses={
        status.HTTP_201_CREATED: {
            "description": "Связи по размерам созданы (или входной список был пуст).",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У роли нет права добавлять размеры к кроссовку.",
        },
        status.HTTP_409_CONFLICT: {
            "description": (
                "Нельзя добавить размеры: такой размер уже привязан к кроссовку или конфликт данных."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Некорректное тело запроса, sneaker_id или заголовок X-User-Role."
            ),
        },
    },
)
async def add_sizes_to_sneaker(
        sneaker_id: int,
        sneaker_sizes_create: SneakerSizesCreate,
        session: AsyncSession = Depends(db_helper.session_getter),
        producer: AIOKafkaProducer = Depends(get_kafka_producer),
) -> list[SneakerSizeAssociation]:
    sneaker_sizes_data = sneaker_sizes_create.model_dump()
    size_list = [size.model_dump() for size in sneaker_sizes_create.sizes]

    associations = await add_sizes_to_sneaker_service(
        session=session,
        sneaker_id=sneaker_id,
        size_list=size_list,
    )

    await publish_sneaker_sizes_created(
        producer=producer,
        sneaker_id=sneaker_id,
        sneaker_sizes_data=sneaker_sizes_data,
    )
    return associations


@router.delete(
    "/{sneaker_id}/sizes",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
    dependencies=(Depends(check_role_permissions("details.sneaker.size.delete")),),
    summary="Удалить размеры у кроссовка",
    description=(
        "Удаляет связи кроссовка с указанными размерами по списку id размеров в query. "
        "Ответ без тела. Требуются X-User-Role и право на удаление. "
        "Если связей не было, ответ всё равно успешен."
    ),
    responses={
        status.HTTP_204_NO_CONTENT: {
            "description": "Связи удалены или отсутствовали.",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У роли нет права удалять размеры у кроссовка.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Некорректный sneaker_id, список size_ids в query или заголовок X-User-Role."
            ),
        },
    },
)
async def delete_sizes_from_sneaker(
        sneaker_id: int,
        size_ids: list[int],
        session: AsyncSession = Depends(db_helper.session_getter),
        producer: AIOKafkaProducer = Depends(get_kafka_producer),
) -> None:
    await delete_sneaker_associations_service(
        session=session,
        sneaker_id=sneaker_id,
        assoc_ids=size_ids,
        sneaker_association_model=SneakerSizeAssociation,
        field_name="size_id",
    )

    await publish_sneaker_sizes_deleted(
        producer=producer,
        sneaker_id=sneaker_id,
        size_ids=size_ids,
    )


@router.patch(
    "/{sneaker_id}/sizes",
    response_model=SneakerSizeResponse,
    status_code=status.HTTP_200_OK,
    dependencies=(Depends(check_role_permissions("details.sneaker.size.update")),),
    summary="Обновить количество по размеру",
    description=(
        "Меняет количество единиц на складе для пары кроссовок–размер, указанной в теле. "
        "Возвращает обновлённую связь. Нужны X-User-Role и право на изменение. "
        "Если для этого кроссовка нет связи с указанным размером, запрос отклоняется."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Остаток по размеру обновлён.",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У роли нет права изменять остатки по размеру.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": (
                "Связь кроссовка с указанным размером не найдена."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Некорректное тело запроса, sneaker_id или заголовок X-User-Role."
            ),
        },
    },
)
async def update_sneaker_size_quantity(
        sneaker_id: int,
        sneaker_size_update: SneakerSizeUpdate,
        session: AsyncSession = Depends(db_helper.session_getter),
        producer: AIOKafkaProducer = Depends(get_kafka_producer),
) -> SneakerSizeAssociation:
    size_id = sneaker_size_update.size.size_id
    quantity = sneaker_size_update.size.quantity

    sneaker_size = await update_sneaker_size_quantity_service(
        session=session,
        sneaker_id=sneaker_id,
        size_id=size_id,
        quantity=quantity,
    )

    await publish_sneaker_size_updated(
        producer=producer,
        sneaker_id=sneaker_id,
        size_id=size_id,
        quantity=quantity,
    )
    return sneaker_size
    

@router.get(
    "/{sneaker_id}/sizes",
    response_model=list[SneakerSizeResponse],
    status_code=status.HTTP_200_OK,
    dependencies=(Depends(check_role_permissions("details.sneaker.size.view")),),
    summary="Получить размеры кроссовка",
    description=(
        "Возвращает все связи кроссовка с размерами и количествами. "
        "Список может быть пустым. Требуются X-User-Role и право на просмотр."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Список размеров с остатками (возможен пустой список).",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У роли нет права просматривать размеры кроссовка.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Некорректный sneaker_id или заголовок X-User-Role.",
        },
    },
)
async def get_sneaker_sizes(
        sneaker_id: int,
        session: AsyncSession = Depends(db_helper.session_getter),
) -> list[SneakerSizeAssociation]:
    return await get_sneaker_associations_service(
        session=session,
        sneaker_association_model=SneakerSizeAssociation,
        sneaker_id=sneaker_id,
    )
