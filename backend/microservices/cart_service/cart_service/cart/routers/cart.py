from typing import Any

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from microservices.cart_service.cart_service.cart.config import settings
from microservices.cart_service.cart_service.cart.models import db_helper
from microservices.cart_service.cart_service.cart.schemas import CartResponse
from microservices.cart_service.cart_service.cart.dependencies.user_id import get_current_user_id
from microservices.cart_service.cart_service.cart.services.cart.delete import delete_cart_service
from microservices.cart_service.cart_service.cart.services.cart.orchestrators import get_cart_orchestrator

router = APIRouter(
    prefix=settings.api.build_path(settings.api.root, settings.api.v1.prefix),
    tags=["Корзина"],
)


@router.get(
    "/",
    response_model=CartResponse,
    status_code=status.HTTP_200_OK,
    summary="Получить корзину пользователя",
    description=(
        "Возвращает корзину пользователя со списком позиций и итоговой суммой. "
        "Пользователь задаётся заголовком X-User-Id; в ответе только его корзина. "
        "Список позиций может быть пустым, если в корзину ещё ничего не добавляли."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Корзина с позициями и итоговой суммой.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": "У этого пользователя нет корзины.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Нет заголовка X-User-Id или некорректное значение.",
        },
    },
)
async def get_cart(
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> dict[str, Any]:
    return await get_cart_orchestrator(
        session=session,
        user_id=user_id,
    )


@router.delete(
    "/",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Очистить корзину пользователя",
    description=(
        "Удаляет корзину пользователя и все позиции в ней. "
        "Пользователь задаётся заголовком X-User-Id. "
        "Запрос завершается успешно и если у пользователя корзины не было."
    ),
    responses={
        status.HTTP_204_NO_CONTENT: {
            "description": "Корзина удалена или удалять было нечего.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Нет заголовка X-User-Id или некорректное значение.",
        },
    },
)
async def delete_cart(
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> None:
    await delete_cart_service(
        session=session,
        user_id=user_id,
    )
