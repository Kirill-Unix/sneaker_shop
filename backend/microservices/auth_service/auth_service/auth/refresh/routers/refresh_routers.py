from fastapi import APIRouter, status
from fastapi.params import Depends, Cookie
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from microservices.auth_service.auth_service.auth.config import settings

from microservices.auth_service.auth_service.auth.models import db_helper
from microservices.auth_service.auth_service.auth.refresh.services.orchestrators import (
    update_refresh_token_orchestrator,
)
from microservices.auth_service.auth_service.auth.schemas import RefreshSessionResponse

refresh_router = APIRouter(
    prefix=settings.api.build_path(
        settings.api.root,
        settings.api.v1.prefix,
        settings.api.v1.refresh,
    ),
    tags=["Refresh Token"],
)


@refresh_router.post(
    "/",
    response_model=RefreshSessionResponse,
    status_code=status.HTTP_200_OK,
    summary="Обновить пару токенов по refresh",
    description=(
        "По действительному refresh-токену из cookie выпускает новый access-токен (cookie) "
        "и новый refresh-токен: значение свежего refresh возвращается в теле ответа и "
        "также записывается в cookie. "
        "Параметр token_aud задаёт список audience для access-токена и должен соответствовать "
        "правилам сервера (подмножество разрешённых значений). "
        "Предыдущий refresh после успеха помечается использованным и больше не принимается."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": (
                "Выданы новые токены: в теле — строка refresh-токена, в Set-Cookie — access и refresh."
            ),
        },
        status.HTTP_404_NOT_FOUND: {
            "description": (
                "Не удалось продолжить сессию: refresh-токен недействителен, просрочен, отозван "
                "или для пользователя не найдена роль, необходимая для выпуска access-токена."
            ),
        },
        status.HTTP_409_CONFLICT: {
            "description": (
                "Конфликт при фиксации отзыва refresh-токена (например, повторное использование "
                "уже ротированного токена)."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Отсутствует cookie refresh_session_cookie или некорректны входные параметры."
            ),
        },
    },
)
async def update_refresh_token(
        response: Response,
        token_aud: list[str],
        session: AsyncSession = Depends(db_helper.session_getter),
        refresh_token: str = Cookie(alias="refresh_session_cookie"),
) -> RefreshSessionResponse:
    new_refresh_token = await update_refresh_token_orchestrator(
        session=session,
        response=response,
        token_aud=token_aud,
        refresh_token=refresh_token,
    )
    return RefreshSessionResponse(refresh_token=new_refresh_token)
