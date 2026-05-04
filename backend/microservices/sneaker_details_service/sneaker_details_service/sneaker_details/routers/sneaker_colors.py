from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.config import settings

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.schemas import (
    SneakerAssocsCreate,
    SneakerColorResponse,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.dependencies.permissions import (
    check_role_permissions,
)

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.models import (
    SneakerColorAssociation,
    db_helper,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.sneaker_association.create import (
    create_sneaker_associations_service,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.sneaker_association.delete import (
    delete_sneaker_associations_service,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.sneaker_association.fetch import (
    get_sneaker_associations_service,
)

router = APIRouter(
    prefix=settings.api.build_path(
        settings.api.root,
        settings.api.v1.prefix,
        settings.api.v1.sneakers,
    ),
    tags=["Sneaker Colors"],
)


@router.post(
    "/{sneaker_id}/colors",
    response_model=list[SneakerColorResponse],
    status_code=status.HTTP_201_CREATED,
    dependencies=(Depends(check_role_permissions("details.sneaker.color.create")),),
    summary="Добавить цвета к кроссовку",
    description=(
        "Создаёт связи между кроссовком и переданными цветами. Возвращает список созданных связей. "
        "Если список цветов в теле пуст, ответ — пустой список. "
        "Нужны заголовок X-User-Role и право на добавление цветов. "
        "Повторное добавление уже существующей связи или другой конфликт данных приводит к отказу."
    ),
    responses={
        status.HTTP_201_CREATED: {
            "description": "Связи созданы (или список для добавления был пуст).",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У роли нет права добавлять цвета к кроссовку.",
        },
        status.HTTP_409_CONFLICT: {
            "description": (
                "Нельзя создать связи: дублирование или иной конфликт с существующими данными."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Некорректное тело запроса, sneaker_id или заголовок X-User-Role."
            ),
        },
    },
)
async def add_colors_to_sneaker(
        sneaker_id: int,
        sneaker_associations_create: SneakerAssocsCreate,
        session: AsyncSession = Depends(db_helper.session_getter),
) -> list[SneakerColorAssociation]:
    color_ids = sneaker_associations_create.assoc_ids

    return await create_sneaker_associations_service(
        session=session,
        sneaker_id=sneaker_id,
        assoc_ids=color_ids,
        sneaker_association_model=SneakerColorAssociation,
        field_name="color_id",
    )


@router.delete(
    "/{sneaker_id}/colors",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
    dependencies=(Depends(check_role_permissions("details.sneaker.color.delete")),),
    summary="Удалить цвета у кроссовка",
    description=(
        "Удаляет связи кроссовка с указанными цветами по списку id цветов в query. "
        "Ответ без тела. Требуются X-User-Role и право на удаление. "
        "Если указанных связей не было, операция всё равно считается выполненной."
    ),
    responses={
        status.HTTP_204_NO_CONTENT: {
            "description": "Связи удалены или отсутствовали.",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У роли нет права удалять цвета у кроссовка.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Некорректный sneaker_id, список color_ids в query или заголовок X-User-Role."
            ),
        },
    },
)
async def delete_colors_from_sneaker(
        sneaker_id: int,
        color_ids: list[int],
        session: AsyncSession = Depends(db_helper.session_getter),
) -> None:
    await delete_sneaker_associations_service(
        session=session,
        sneaker_id=sneaker_id,
        assoc_ids=color_ids,
        sneaker_association_model=SneakerColorAssociation,
        field_name="color_id",
    )


@router.get(
    "/{sneaker_id}/colors",
    response_model=list[SneakerColorResponse],
    status_code=status.HTTP_200_OK,
    dependencies=(Depends(check_role_permissions("details.sneaker.color.view")),),
    summary="Получить цвета кроссовка",
    description=(
        "Возвращает все связи кроссовка с цветами по id модели. "
        "Список может быть пустым, если цвета не привязаны. "
        "Нужны X-User-Role и право на просмотр."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Список связей (возможен пустой список).",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У роли нет права просматривать цвета кроссовка.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Некорректный sneaker_id или заголовок X-User-Role.",
        },
    },
)
async def get_sneaker_colors(
        sneaker_id: int,
        session: AsyncSession = Depends(db_helper.session_getter),
) -> list[SneakerColorAssociation]:
    return await get_sneaker_associations_service(
        session=session,
        sneaker_association_model=SneakerColorAssociation,
        sneaker_id=sneaker_id,
    )
