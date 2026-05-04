from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.config import settings
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.models import db_helper, Material
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.schemas.material import (
    MaterialCreate,
    MaterialResponse,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.record.create import (
    create_record_service,
)
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.services.record.delete import (
    delete_record_service,
)

router = APIRouter(
    prefix=settings.api.build_path(
        settings.api.root,
        settings.api.v1.prefix,
        settings.api.v1.materials,
    ),
    tags=["Material"],
)


@router.post(
    "/",
    response_model=MaterialResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать материал",
    description="Создаёт запись материала.",
    responses={
        status.HTTP_409_CONFLICT: {
            "description": "Запись с конфликтующими уникальными полями уже существует.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Ошибка валидации входных данных.",
        },
    },
)
async def create_material(
        material_create: MaterialCreate,
        session: AsyncSession = Depends(db_helper.session_getter),
) -> Material:
    material_data = material_create.model_dump()

    return await create_record_service(
        session=session,
        table_name=Material,
        data=material_data,
    )


@router.delete(
    "/{material_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Удалить материал",
    description="Удаляет материал по идентификатору.",
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Ошибка валидации входных данных.",
        },
    },
)
async def delete_material(
        material_id: int,
        session: AsyncSession = Depends(db_helper.session_getter),
) -> None:
    await delete_record_service(
        session=session,
        table_name=Material,
        record_id=material_id,
    )
