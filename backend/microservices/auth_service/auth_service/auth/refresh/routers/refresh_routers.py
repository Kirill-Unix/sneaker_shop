from fastapi import APIRouter, Cookie, Depends, Query, status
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
    summary="Rotation refresh-токена и выпуск access JWT",
    description=(
        f"Читает действующий refresh-токен из HttpOnly-cookie `{settings.cookie.refresh_cookie_name}`, "
        "проверяет его в БД, помечает прежнюю сессию как отозванную (blacklist) и создаёт новую запись refresh-токена. "
        f"Новый access JWT кладётся только в cookie `{settings.cookie.jwt_cookie_name}`; "
        f"новый refresh-токен — в cookie `{settings.cookie.refresh_cookie_name}`.\n\n"
        "Параметр **token_aud** (повторяющийся query) попадает в claim `aud` access-токена; "
        "набор значений должен быть подмножеством `allowed_audience` сервиса, иначе выпуск JWT завершится ошибкой."
    ),
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Ошибка валидации FastAPI: нет обязательных query `token_aud`, "
                "отсутствует cookie refresh-сессии или неверный формат входных данных."
            ),
        },
    },
)
async def update_refresh_token(
        response: Response,
        token_aud: list[str] = Query(...),
        session: AsyncSession = Depends(db_helper.session_getter),
        refresh_token: str = Cookie(alias=settings.cookie.refresh_cookie_name),
) -> RefreshSessionResponse:
    new_refresh_token = await update_refresh_token_orchestrator(
        session=session,
        response=response,
        token_aud=token_aud,
        refresh_token=refresh_token,
    )
    return RefreshSessionResponse(refresh_token=new_refresh_token)
