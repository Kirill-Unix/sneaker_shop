from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.config import settings
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.models import db_helper, Country
from microservices.sneaker_details_service.sneaker_details_service.sneaker_details.schemas.country import (
    CountryCreate,
    CountryResponse,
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
        settings.api.v1.countries,
    ),
    tags=["Country"],
)


@router.post(
    "/",
    response_model=CountryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать страну",
    description="Создаёт запись страны.",
    responses={
        status.HTTP_409_CONFLICT: {
            "description": "Запись с конфликтующими уникальными полями уже существует.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Ошибка валидации входных данных.",
        },
    },
)
async def create_country(
        country_create: CountryCreate,
        session: AsyncSession = Depends(db_helper.session_getter),
) -> Country:
    country_data = country_create.model_dump()

    return await create_record_service(
        session=session,
        table_name=Country,
        data=country_data,
    )


@router.delete(
    "/{country_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Удалить страну",
    description="Удаляет страну по идентификатору.",
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Ошибка валидации входных данных.",
        },
    },
)
async def delete_country(
        country_id: int,
        session: AsyncSession = Depends(db_helper.session_getter),
) -> None:
    await delete_record_service(
        session=session,
        table_name=Country,
        record_id=country_id,
    )
