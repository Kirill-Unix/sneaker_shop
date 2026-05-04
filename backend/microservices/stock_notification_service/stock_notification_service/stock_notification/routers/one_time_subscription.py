from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from microservices.stock_notification_service.stock_notification_service.stock_notification.config import settings
from microservices.stock_notification_service.stock_notification_service.stock_notification.dependencies.user_id import (
    get_current_user_id,
)
from microservices.stock_notification_service.stock_notification_service.stock_notification.models import (
    db_helper, UserSneakerOneTimeSubscription,
)
from microservices.stock_notification_service.stock_notification_service.stock_notification.schemas import (
    SubscriptionCreate,
    UserSneakerOneTimeSubscriptionResponse,
)
from microservices.stock_notification_service.stock_notification_service.stock_notification.services.subscription.one_time.deactivate import (
    deactivate_user_one_time_subscription_service,
)
from microservices.stock_notification_service.stock_notification_service.stock_notification.services.subscription.one_time.deactivate_bulk import (
    deactivate_all_one_time_subscriptions_for_user_service,
)
from microservices.stock_notification_service.stock_notification_service.stock_notification.services.subscription.one_time.fetch import (
    get_active_one_time_subscriptions_for_user_service,
)
from microservices.stock_notification_service.stock_notification_service.stock_notification.services.subscription.orchestrators import (
    create_user_one_time_subscription_orchestrator,
    reactivate_all_one_time_subscriptions_for_user_orchestrator,
)

router = APIRouter(
    prefix=settings.api.build_path(
        settings.api.root,
        settings.api.v1.one_time_prefix,
    ),
    tags=["Одноразовые подписки"],
)


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=UserSneakerOneTimeSubscriptionResponse,
    summary="Создать или восстановить одноразовую подписку",
    description=(
        "Создаёт одноразовую подписку на уведомление о появлении размера у выбранной модели. "
        "Модель должна существовать и быть активной. Размер должен относиться к этой модели "
        "и в логике этого сервиса считаться сейчас недоступным. "
        "У пользователя не должно быть активной одноразовой и активной постоянной подписки "
        "на ту же пару модель/размер. "
        "Если пользователь ранее сам отключил одноразовую подписку на эту пару, "
        "она снова включается вместо создания новой записи. "
        "Нужен заголовок **X-User-Id**."
    ),
    responses={
        status.HTTP_201_CREATED: {
            "description": "Подписка создана или ранее отключённая пользователем снова активирована.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": (
                "Модель не найдена или комбинация модель/размер не подходит под требования "
                "(в том числе неизвестная пара модель/размер)."
            ),
        },
        status.HTTP_409_CONFLICT: {
            "description": (
                "Модель неактивна;\n"
                "или уже есть активная одноразовая подписка на эту пару модель/размер;\n"
                "или есть активная постоянная подписка на эту же пару;\n"
                "или нарушено ограничение уникальности при сохранении."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Тело запроса не прошло проверку или поля имеют неверный тип.",
        },
    },
)
async def create_user_one_time_subscription(
        subscription_create: SubscriptionCreate,
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> UserSneakerOneTimeSubscription:
    sneaker_id = subscription_create.sneaker_id
    size_id = subscription_create.size_id

    return await create_user_one_time_subscription_orchestrator(
        session=session,
        user_id=user_id,
        sneaker_id=sneaker_id,
        size_id=size_id,
    )


@router.patch(
    "/deactivate",
    response_model=list[UserSneakerOneTimeSubscriptionResponse],
    status_code=status.HTTP_200_OK,
    summary="Отключить все одноразовые подписки",
    description=(
        "Отключает все активные одноразовые подписки пользователя, "
        "по которым уведомление ещё не отправлялось. "
        "В ответе — обновлённые записи; **массив может быть пустым**, если ничего не подошло. "
        "Нужен заголовок **X-User-Id**."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": (
                "Операция выполнена; в ответе перечислены все отключённые подписки "
                "(возможно ни одной)."
            ),
        },
    },
)
async def deactivate_all_one_time_subscriptions_for_user(
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> list[UserSneakerOneTimeSubscription]:
    subscriptions = await deactivate_all_one_time_subscriptions_for_user_service(
        user_id=user_id,
        session=session,
    )
    return subscriptions


@router.patch(
    "/{subscription_id}/deactivate",
    response_model=UserSneakerOneTimeSubscriptionResponse,
    status_code=status.HTTP_200_OK,
    summary="Отключить одноразовую подписку",
    description=(
        "Отключает одну одноразовую подписку, если она активна "
        "и уведомление по ней ещё не отправлялось. "
        "Менять можно только подписки владельца из **X-User-Id**; для чужих id вернётся «не найдено». "
        "Возвращает обновлённую запись."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Подписка отключена.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": (
                "Подписка не найдена:\n"
                "неверный id;\n"
                "не принадлежит этому пользователю;\n"
                "уже не активна;\n"
                "или уведомление уже отправлено."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Некорректный subscription_id (например, не целое число).",
        },
    },
)
async def deactivate_user_one_time_subscription(
        subscription_id: int,
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> UserSneakerOneTimeSubscription:
    return await deactivate_user_one_time_subscription_service(
        subscription_id=subscription_id,
        user_id=user_id,
        session=session,
    )


@router.patch(
    "/{subscription_id}/reactivate",
    response_model=UserSneakerOneTimeSubscriptionResponse,
    status_code=status.HTTP_200_OK,
    summary="Включить одноразовую подписку снова",
    description=(
        "Включает одноразовую подписку, которую пользователь ранее отключил сам. "
        "Запись должна принадлежать **X-User-Id** и быть неактивной по инициативе пользователя. "
        "Не должно быть другой активной одноразовой и активной постоянной подписки "
        "на ту же модель и размер. "
        "Возвращает обновлённую запись."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Подписка снова активна.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": (
                "Подписка не найдена для этого id и пользователя;\n"
                "или она всё ещё активна;\n"
                "или отключена системой, а не пользователем."
            ),
        },
        status.HTTP_409_CONFLICT: {
            "description": (
                "Уже есть активная одноразовая подписка на эту пару модель/размер;\n"
                "или активная постоянная подписка мешает повторному включению."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Некорректный subscription_id (например, не целое число).",
        },
    },
)
async def reactivate_all_one_time_subscriptions_for_user(
        subscription_id: int,
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> UserSneakerOneTimeSubscription:
    return await reactivate_all_one_time_subscriptions_for_user_orchestrator(
        session=session,
        user_id=user_id,
        subscription_id=subscription_id,
    )


@router.get(
    "/",
    response_model=list[UserSneakerOneTimeSubscriptionResponse],
    status_code=status.HTTP_200_OK,
    summary="Получить активные одноразовые подписки",
    description=(
        "Возвращает все активные одноразовые подписки для **X-User-Id**. "
        "Список может быть пустым."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Подписки успешно возвращены (массив может быть пустым).",
        },
    },
)
async def get_active_one_time_subscriptions_for_user(
        user_id: int = Depends(get_current_user_id),
        session: AsyncSession = Depends(db_helper.session_getter),
) -> list[UserSneakerOneTimeSubscription]:
    subscriptions = await get_active_one_time_subscriptions_for_user_service(
        user_id=user_id,
        session=session,
    )
    return list(subscriptions)
