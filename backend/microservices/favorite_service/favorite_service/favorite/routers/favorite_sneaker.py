from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from microservices.favorite_service.favorite_service.favorite.models import (
    FavoriteSneakerAssociation,
    db_helper,
)
from microservices.favorite_service.favorite_service.favorite.schemas import (
    FavoriteSneakerCreate,
    FavoriteSneakerResponse,
)

from microservices.favorite_service.favorite_service.favorite.dependencies.user_id import get_current_user_id
from microservices.favorite_service.favorite_service.favorite.config import settings
from microservices.favorite_service.favorite_service.favorite.services.favorite_sneaker.delete import (
    delete_sneaker_from_favorite_service,
)
from microservices.favorite_service.favorite_service.favorite.services.favorite_sneaker.orchestrators import (
    create_sneaker_to_favorite_orchestrator,
)
from microservices.favorite_service.favorite_service.favorite.services.favorite_sneaker.update import (
    update_sneaker_in_favorite_service,
)

router = APIRouter(
    prefix=settings.api.build_path(
        settings.api.root, settings.api.v1.prefix, settings.api.v1.sneakers
    ),
    tags=["Favorite Sneaker"],
)


@router.post(
    "/",
    response_model=FavoriteSneakerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить позицию в избранное",
    description=(
        "Создаёт связь кроссовок и размера в избранном при отсутствии такой позиции."
    ),
    responses={
        status.HTTP_404_NOT_FOUND: {
            "description": "Нет избранного пользователя или кроссовок с указанным идентификатором.",
        },
        status.HTTP_409_CONFLICT: {
            "description": "Такая позиция уже есть в избранном или размер недоступен для данной модели.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Ошибка валидации входных данных.",
        },
    },
)
async def create_sneaker_to_favorite(
        item_create: FavoriteSneakerCreate,
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> FavoriteSneakerAssociation:
    sneaker_id = item_create.sneaker_id
    size_id = item_create.size_id

    return await create_sneaker_to_favorite_orchestrator(
        session=session,
        user_id=user_id,
        sneaker_id=sneaker_id,
        size_id=size_id,
    )


@router.put(
    "/{favorite_sneaker_id}",
    response_model=FavoriteSneakerResponse,
    status_code=status.HTTP_200_OK,
    summary="Сменить размер позиции в избранном",
    description="Обновляет размер у существующей позиции избранного пользователя.",
    responses={
        status.HTTP_404_NOT_FOUND: {
            "description": "Позиция не найдена в избранном пользователя.",
        },
        status.HTTP_409_CONFLICT: {
            "description": "Указанный размер не привязан к модели в этой позиции.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Ошибка валидации входных данных.",
        },
    },
)
async def update_sneaker_in_favorite(
        favorite_sneaker_id: int,
        size_id: int,
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> FavoriteSneakerAssociation:
    return await update_sneaker_in_favorite_service(
        session=session,
        favorite_sneaker_id=favorite_sneaker_id,
        size_id=size_id,
        user_id=user_id,
    )


@router.delete(
    "/{favorite_sneaker_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Удалить позицию из избранного",
    description="Удаляет позицию, если она принадлежит избранному текущего пользователя.",
    responses={
        status.HTTP_404_NOT_FOUND: {
            "description": "Позиция отсутствует или не относится к избранному пользователя.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Ошибка валидации входных данных.",
        },
    },
)
async def delete_sneaker_from_favorite(
        favorite_sneaker_id: int,
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> None:
    await delete_sneaker_from_favorite_service(
        session=session,
        user_id=user_id,
        favorite_sneaker_id=favorite_sneaker_id,
    )
