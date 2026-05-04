from typing import Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from microservices.catalog_service.catalog_service.catalog.config import settings
from microservices.catalog_service.catalog_service.catalog.models import db_helper
from microservices.catalog_service.catalog_service.catalog.schemas import SneakerListResponse
from microservices.catalog_service.catalog_service.catalog.services.sneaker.fetch import get_sneakers_service

router = APIRouter(
    prefix=settings.api.build_path(
        settings.api.root,
        settings.api.v1.prefix,
    ),
    tags=["Catalog"],
)


@router.get(
    "/",
    response_model=SneakerListResponse,
    status_code=status.HTTP_200_OK,
    summary="Получить список кроссовок",
    description=(
        "Возвращает страницу каталога: общее число подходящих моделей и карточки "
        "для запрошенной страницы. В выборку попадают только модели, которые в "
        "каталоге доступны к показу. Список на странице может быть пустым, "
        "если фильтрам ничего не соответствует; total_count в этом случае будет нулём. "
        "Параметры page и limit задают пагинацию: номер страницы не ниже 1, "
        "на странице не больше 100 записей (большие значения limit ограничиваются). "
        "Фильтры: подстрока в названии модели (без учёта регистра), диапазон цены, "
        "пол модели — только «мужские», «женские» или «унисекс» (регистр не важен); "
        "при другом значении gender фильтр по полу не применяется. "
        "Также можно сузить выборку по подстроке названия бренда и по размеру "
        "в европейской размерной шкале. "
        "Если нижняя или верхняя граница цены отрицательная, эта граница в условие "
        "не входит. Если верхняя граница меньше нижней, верхняя выравнивается до нижней. "
        "Сортировка: sort_by может быть price, created_at или name, order — возрастание "
        "или убывание; при неизвестном sort_by порядок такой же, как по дате создания "
        "от новых к старым."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": (
                "Страница каталога: общее число записей и список карточек на странице."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "Некорректный тип или формат query-параметра "
                "(страница, лимит, цена, размер и др.)."
            ),
        },
    },
)
async def get_sneakers(
        session: AsyncSession = Depends(db_helper.session_getter),
        page: Optional[int] = 1,
        limit: Optional[int] = 30,
        name: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        gender: Optional[str] = None,
        brand_name: Optional[str] = None,
        size: Optional[float] = None,
        sort_by: Optional[str] = None,
        order: Optional[str] = "asc",
):
    return await get_sneakers_service(
        session=session,
        page=page,
        limit=limit,
        name=name,
        min_price=min_price,
        max_price=max_price,
        gender=gender,
        brand_name=brand_name,
        size=size,
        sort_by=sort_by,
        order=order,
    )
