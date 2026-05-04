from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.config import settings

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.models import (
    SneakerMaterialAssociation,
    db_helper,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.schemas import (
    SneakerAssocsCreate,
    SneakerMaterialResponse,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.dependencies.permissions import (
    check_role_permissions,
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
    tags=["Sneaker Materials"],
)


@router.post(
    "/{sneaker_id}/materials",
    response_model=list[SneakerMaterialResponse],
    status_code=status.HTTP_201_CREATED,
    dependencies=(Depends(check_role_permissions("details.sneaker.material.create")),),
    summary="Добавить материалы к кроссовку",
    description=(
        "Создаёт связи между кроссовком и переданными материалами. Возвращает список созданных связей. "
        "Пустой список в теле даёт пустой ответ без новых записей. "
        "Требуются X-User-Role и право на добавление. "
        "Дублирование связи или иной конфликт данных приводит к отказу."
    ),
    responses={
        status.HTTP_201_CREATED: {
            "description": "Связи созданы (или список для добавления был пуст).",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У роли нет права добавлять материалы к кроссовку.",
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
async def add_materials_to_sneaker(
        sneaker_id: int,
        sneaker_associations_create: SneakerAssocsCreate,
        session: AsyncSession = Depends(db_helper.session_getter),
) -> list[SneakerMaterialAssociation]:
    material_ids = sneaker_associations_create.assoc_ids

    return await create_sneaker_associations_service(
        session=session,
        sneaker_id=sneaker_id,
        assoc_ids=material_ids,
        sneaker_association_model=SneakerMaterialAssociation,
        field_name="material_id",
    )


@router.delete(
    "/{sneaker_id}/materials",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
    dependencies=(Depends(check_role_permissions("details.sneaker.material.delete")),),
    summary="Удалить материалы у кроссовка",
    description=(
        "Удаляет связи кроссовка с указанными материалами (id в query). Ответ без тела. "
        "Нужны X-User-Role и право на удаление. "
        "Отсутствие таких связей не делает запрос ошибкой."
    ),
    responses={
        status.HTTP_204_NO_CONTENT: {
            "description": "Связи удалены или отсутствовали.",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У роли нет права удалять материалы у кроссовка.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Некорректный sneaker_id, список material_ids в query или заголовок X-User-Role."
            ),
        },
    },
)
async def delete_materials_from_sneaker(
        sneaker_id: int,
        material_ids: list[int],
        session: AsyncSession = Depends(db_helper.session_getter),
) -> None:
    await delete_sneaker_associations_service(
        session=session,
        sneaker_id=sneaker_id,
        assoc_ids=material_ids,
        sneaker_association_model=SneakerMaterialAssociation,
        field_name="material_id",
    )


@router.get(
    "/{sneaker_id}/materials",
    response_model=list[SneakerMaterialResponse],
    status_code=status.HTTP_200_OK,
    dependencies=(Depends(check_role_permissions("details.sneaker.material.view")),),
    summary="Получить материалы кроссовка",
    description=(
        "Возвращает связи кроссовка с материалами. Список может быть пустым. "
        "Требуются X-User-Role и право на просмотр."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Список связей (возможен пустой список).",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Не указана роль в заголовке X-User-Role (пустое значение).",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У роли нет права просматривать материалы кроссовка.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Некорректный sneaker_id или заголовок X-User-Role.",
        },
    },
)
async def get_sneaker_materials(
        sneaker_id: int,
        session: AsyncSession = Depends(db_helper.session_getter),
) -> list[SneakerMaterialAssociation]:
    return await get_sneaker_associations_service(
        session=session,
        sneaker_association_model=SneakerMaterialAssociation,
        sneaker_id=sneaker_id,
    )
