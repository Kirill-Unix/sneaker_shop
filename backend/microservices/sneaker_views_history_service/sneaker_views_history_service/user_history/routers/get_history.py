from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from microservices.sneaker_views_history_service.sneaker_views_history_service.user_history.config import settings
from microservices.sneaker_views_history_service.sneaker_views_history_service.user_history.dependencies.user_id import (
    get_current_user_id,
)
from microservices.sneaker_views_history_service.sneaker_views_history_service.user_history.models import (
    SneakerViewsHistory,
)
from microservices.sneaker_views_history_service.sneaker_views_history_service.user_history.models.db_helper import (
    db_helper,
)
from microservices.sneaker_views_history_service.sneaker_views_history_service.user_history.schemas import (
    SneakerViewsHistoryResponse,
)
from microservices.sneaker_views_history_service.sneaker_views_history_service.user_history.services.sneaker_view_history.fetch import (
    get_user_sneaker_view_history_service,
)

router = APIRouter(
    prefix=settings.api.build_path(settings.api.root, settings.api.v1.prefix),
    tags=["Sneakers Views"],
)


@router.get(
    "/",
    response_model=list[SneakerViewsHistoryResponse],
    status_code=status.HTTP_200_OK,
    summary="История просмотров кроссовок пользователя",
    description=(
        "Возвращает актуальные записи истории из ClickHouse, по убыванию времени просмотра."
    ),
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Ошибка валидации входных данных.",
        },
    },
)
async def get_user_sneaker_view_history(
        session: Session = Depends(db_helper.session_getter),
        user_id: int = Depends(get_current_user_id),
) -> list[SneakerViewsHistory]:
    records = await get_user_sneaker_view_history_service(session=session, user_id=user_id)
    return list(records)
