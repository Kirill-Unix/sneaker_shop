from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response


from microservices.favorite_service.favorite_service.favorite.config import settings

from microservices.favorite_service.favorite_service.favorite.models import db_helper, Favorite
from microservices.favorite_service.favorite_service.favorite.schemas import FavoriteResponse
from microservices.favorite_service.favorite_service.favorite.dependencies.user_id import get_current_user_id

from microservices.favorite_service.favorite_service.favorite.services.favorite.delete import delete_favorite_service
from microservices.favorite_service.favorite_service.favorite.services.favorite.fetch import get_favorite_service

router = APIRouter(
    prefix=settings.api.build_path(settings.api.root, settings.api.v1.prefix),
    tags=["Favorite"],
)


@router.get(
    "/",
    response_model=FavoriteResponse,
    status_code=status.HTTP_200_OK,
    summary="Получить избранное пользователя",
    description=(
        "Возвращает коллекцию избранного пользователя из заголовка X-User-Id "
        "вместе со списком позиций (кроссовки и выбранные размеры). "
        "Список позиций может быть пустым. "
        "Пользователь работает только со своей коллекцией."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Данные избранного возвращены.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": (
                "Коллекция избранного для этого пользователя не найдена."
            ),
        },
    },
)
async def get_favorite(
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> Favorite:
    return await get_favorite_service(
        session=session,
        user_id=user_id,
    )


@router.delete(
    "/",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
    summary="Удалить коллекцию избранного",
    description=(
        "Полностью удаляет коллекцию избранного пользователя из заголовка X-User-Id "
        "и все связанные позиции. "
        "Если коллекции ещё не было, ответ успешный — повторный вызов безопасен."
    ),
    responses={
        status.HTTP_204_NO_CONTENT: {
            "description": "Коллекция удалена или изначально отсутствовала.",
        },
    },
)
async def delete_favorite(
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> None:
    await delete_favorite_service(
        session=session,
        user_id=user_id,
    )
