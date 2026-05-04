from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

import redis.asyncio as aioredis

from infrastructure.redis_client.redis_connection.factory import get_redis_factory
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
from microservices.sneaker_views_history_service.sneaker_views_history_service.user_history.services.sneaker_view_history.orchestrators import (
    get_user_sneaker_view_recent_history_orchestrator,
)

router = APIRouter(
    prefix=settings.api.build_path(
        settings.api.root, settings.api.v1.prefix, settings.api.v1.recent
    ),
    tags=["Sneakers Views"],
)


@router.get(
    "/",
    response_model=list[SneakerViewsHistoryResponse],
    status_code=status.HTTP_200_OK,
    summary="Получить недавнюю историю просмотров",
    description=(
        "Формирует выдачу недавней истории просмотров пользователя по "
        "идентификатору из заголовка «X-User-Id». Когда уже есть оперативные данные по "
        "просмотрам, порядок в ответе — от более поздних просмотров к более ранним. Если "
        "таких данных ещё нет, метод строит ответ из сохранённой истории не более чем "
        "для тридцати моделей (по каждой — последнее посещение) и в фоне подготовит "
        "оперативные данные для следующих запросов; в этом случае порядок строк "
        "совпадает с порядком выборки из хранилища. Список может быть пустым."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": (
                "Список успешно сформирован; может быть пустым при отсутствии истории "
                "просмотров."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Заголовок «X-User-Id» отсутствует или содержит значение "
                "в недопустимом формате для числового идентификатора пользователя."
            ),
        },
    },
)
async def get_user_sneaker_view_recent_history(
        # request: Request,
        user_id: int = Depends(get_current_user_id),
        session: Session = Depends(db_helper.session_getter),
        redis_client: aioredis.Redis = Depends(
            get_redis_factory(
                password=settings.redis_config.redis_password,
                host=settings.redis_config.redis_host,
                port=settings.redis_config.redis_port,
                db=settings.redis_config.redis_db,
            )
        ),
) -> list[SneakerViewsHistory]:
    # redis_client = request.state.redis_client

    return await get_user_sneaker_view_recent_history_orchestrator(
        user_id=user_id,
        session=session,
        redis_client=redis_client,
    )
