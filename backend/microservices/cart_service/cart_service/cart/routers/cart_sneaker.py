from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from microservices.cart_service.cart_service.cart.models import CartSneakerAssociation, db_helper
from microservices.cart_service.cart_service.cart.schemas import (
    CartSneakerCreate,
    CartSneakerResponse,
)

from microservices.cart_service.cart_service.cart.dependencies.user_id import get_current_user_id
from microservices.cart_service.cart_service.cart.config import settings
from microservices.cart_service.cart_service.cart.services.cart_sneaker.delete import (
    delete_sneaker_from_cart_service,
)
from microservices.cart_service.cart_service.cart.services.cart_sneaker.orchestrators import (
    add_sneaker_to_cart_orchestrator,
    update_sneaker_quantity_in_cart_orchestrator,
)
from microservices.cart_service.cart_service.cart.services.cart_sneaker.update import update_sneaker_in_cart_service

router = APIRouter(
    prefix=settings.api.build_path(
        settings.api.root, settings.api.v1.prefix, settings.api.v1.sneakers
    ),
    tags=["Позиции корзины"],
)


@router.post(
    "/",
    response_model=CartSneakerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить товар в корзину",
    description=(
        "Добавляет одну единицу выбранной модели кроссовок в указанном размере в корзину пользователя "
        "(новая позиция создаётся с количеством 1). "
        "У пользователя уже должна быть корзина. "
        "Модель должна существовать, размер — быть доступен для этой модели. "
        "Если такая же модель и размер уже есть в корзине, запрос отклоняется."
    ),
    responses={
        status.HTTP_201_CREATED: {
            "description": "Позиция в корзине создана.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": (
                "У пользователя нет корзины.\n"
                "Модель кроссовок не найдена."
            ),
        },
        status.HTTP_409_CONFLICT: {
            "description": (
                "Этот размер недоступен для данной модели.\n"
                "Такая же пара «модель + размер» уже есть в корзине."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Нет заголовка X-User-Id или некорректное значение.\n"
                "Некорректное тело запроса (например, sneaker_id или size_id)."
            ),
        },
    },
)
async def add_sneaker_to_cart(
        item_create: CartSneakerCreate,
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> CartSneakerAssociation:
    sneaker_id = item_create.sneaker_id
    size_id = item_create.size_id

    return await add_sneaker_to_cart_orchestrator(
        session=session,
        user_id=user_id,
        sneaker_id=sneaker_id,
        size_id=size_id,
    )


@router.put(
    "/{cart_sneaker_id}",
    response_model=CartSneakerResponse,
    status_code=status.HTTP_200_OK,
    summary="Изменить размер позиции",
    description=(
        "Меняет размер у существующей позиции в корзине. "
        "Позиция должна принадлежать корзине пользователя из заголовка X-User-Id. "
        "Новый размер должен быть одним из доступных для этой модели кроссовок."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Позиция обновлена с новым размером.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": "Позиция не найдена в корзине этого пользователя.",
        },
        status.HTTP_409_CONFLICT: {
            "description": "Запрошенный размер недоступен для этой модели.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Нет заголовка X-User-Id или некорректное значение.\n"
                "Некорректные cart_sneaker_id или size_id."
            ),
        },
    },
)
async def update_sneaker_in_cart(
        cart_sneaker_id: int,
        size_id: int,
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> CartSneakerAssociation:
    return await update_sneaker_in_cart_service(
        session=session,
        cart_sneaker_id=cart_sneaker_id,
        size_id=size_id,
        user_id=user_id,
    )


@router.delete(
    "/{cart_sneaker_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Удалить позицию из корзины",
    description=(
        "Удаляет позицию из корзины пользователя по её идентификатору. "
        "Позиция должна принадлежать корзине пользователя из заголовка X-User-Id."
    ),
    responses={
        status.HTTP_204_NO_CONTENT: {
            "description": "Позиция удалена.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": "Позиция не найдена в корзине этого пользователя.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Нет заголовка X-User-Id или некорректное значение.\n"
                "Некорректный cart_sneaker_id."
            ),
        },
    },
)
async def delete_sneaker_from_cart(
        cart_sneaker_id: int,
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> None:
    await delete_sneaker_from_cart_service(
        session=session,
        cart_sneaker_id=cart_sneaker_id,
        user_id=user_id,
    )


@router.patch(
    "/{cart_sneaker_id}",
    response_model=CartSneakerResponse,
    status_code=status.HTTP_200_OK,
    summary="Изменить количество товара",
    description=(
        "Увеличивает или уменьшает количество единиц в позиции корзины на один. "
        "Query-параметр action: 1 — добавить единицу, 0 — убрать единицу. "
        "Позиция должна принадлежать корзине пользователя. "
        "Уменьшение невозможно, если количество уже равно одному."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Позиция после изменения количества.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": (
                "У пользователя нет корзины.\n"
                "Позиция не найдена в корзине этого пользователя.\n"
                "Запрошено уменьшение (action=0), а количество уже равно одному."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Нет заголовка X-User-Id или некорректное значение.\n"
                "Некорректные cart_sneaker_id или action (допустимо 0 или 1)."
            ),
        },
    },
)
async def update_sneaker_quantity_in_cart(
        cart_sneaker_id: int,
        action: int = Query(..., ge=0, le=1),
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> CartSneakerAssociation:
    return await update_sneaker_quantity_in_cart_orchestrator(
        session=session,
        action=action,
        user_id=user_id,
        cart_sneaker_id=cart_sneaker_id,
    )
