from fastapi import APIRouter, status
from fastapi.params import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request

from microservices.auth_service.auth_service.auth.config import settings
from microservices.auth_service.auth_service.auth.models import db_helper
from microservices.auth_service.auth_service.auth.schemas.permissions import (
    RolePermissionsResponse,
    UpdatePermissions,
)
from microservices.auth_service.auth_service.auth.dependencies.permissions import check_role_permissions
from microservices.auth_service.auth_service.auth.services.role_permission.orchestrators import (
    update_role_permissions_orchestrator,
)

router = APIRouter(
    prefix=settings.api.build_path(
        settings.api.root,
        settings.api.v1.prefix,
        settings.api.v1.role_permissions,
    ),
    tags=["Role Permissions"],
)


@router.put(
    "/",
    response_model=RolePermissionsResponse,
    status_code=status.HTTP_200_OK,
    dependencies=(Depends(check_role_permissions("favorite.view")),),
    summary="Заменить набор прав роли",
    description=(
        "Полностью заменяет привязку прав к роли, указанной в заголовке X-User-Role: "
        "в теле передаётся список числовых идентификаторов прав, которые должны остаться у роли. "
        "Требуется заголовок X-User-Role и право «favorite.view» для этой роли в кэше прав доступа. "
        "В ответе — имя роли и список имён выданных прав после сохранения."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Набор прав роли обновлён, в ответе роль и список имён прав.",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Заголовок X-User-Role передан пустым.",
        },
        status.HTTP_403_FORBIDDEN: {
            "description": "У роли из X-User-Role нет необходимого права доступа.",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": "Роль с именем из X-User-Role не найдена в базе данных.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Нет обязательного заголовка X-User-Role или тело запроса не прошло валидацию."
            ),
        },
    },
)
async def update_role_permissions(
        request: Request,
        update_permissions: UpdatePermissions,
        session: AsyncSession = Depends(db_helper.session_getter),
) -> RolePermissionsResponse:
    user_role = request.state.user_role
    redis_client = request.state.redis_client

    list_permissions = update_permissions.list_permission

    permission_names = await update_role_permissions_orchestrator(
        session=session,
        redis_client=redis_client,
        user_role=user_role,
        list_permissions=list_permissions,
    )
    return RolePermissionsResponse(role=user_role, permissions=permission_names)
