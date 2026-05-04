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
    summary="Добавить кроссовки в избранное",
    description=(
        "Добавляет в избранное пару «модель кроссовок + размер» для пользователя "
        "из заголовка X-User-Id. "
        "Размер должен быть допустимым для выбранной модели в данных этого сервиса. "
        "Ту же модель нельзя добавить повторно: при уже существующей позиции "
        "вернётся конфликт. "
        "Пользователь может изменять только своё избранное."
    ),
    responses={
        status.HTTP_201_CREATED: {
            "description": "Позиция создана и возвращена в ответе.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": (
                "Коллекция избранного для пользователя не найдена.\n"
                "Кроссовки с указанным идентификатором не найдены."
            ),
        },
        status.HTTP_409_CONFLICT: {
            "description": (
                "Для этой модели выбран недопустимый размер.\n"
                "Эта модель уже есть в избранном."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Некорректное тело запроса (поля sneaker_id и size_id)."
            ),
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
    summary="Изменить размер позиции в избранном",
    description=(
        "Обновляет размер для позиции в избранном по её id. "
        "Параметр size_id передаётся в query. "
        "Изменить можно только позицию из коллекции пользователя из заголовка X-User-Id; "
        "новый размер должен быть допустим для модели этой позиции. "
        "Возвращает обновлённую позицию."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Размер изменён, возвращена обновлённая позиция.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": (
                "Позиция не найдена или не относится к избранному этого пользователя."
            ),
        },
        status.HTTP_409_CONFLICT: {
            "description": "Указанный размер недоступен для модели этой позиции.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Некорректный формат favorite_sneaker_id или query-параметра size_id."
            ),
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
    response_model=None,
    summary="Удалить позицию из избранного",
    description=(
        "Удаляет позицию в избранном по её id для пользователя из заголовка X-User-Id. "
        "Удалить можно только свою позицию."
    ),
    responses={
        status.HTTP_204_NO_CONTENT: {
            "description": "Позиция удалена из избранного.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": (
                "Позиция не найдена или не относится к избранному этого пользователя."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Некорректный формат path-параметра favorite_sneaker_id.",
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
