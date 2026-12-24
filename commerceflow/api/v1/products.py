"""The product catalogue."""

from typing import Any

from fastapi import APIRouter
from sqlalchemy import select

from commerceflow.api.dependencies import CurrentUser, ManagerUser, PagingDep, SessionDep
from commerceflow.api.envelope import Envelope, wrap, wrap_page
from commerceflow.db.queries import get_or_404, paginate
from commerceflow.domains.audit import service as audit
from commerceflow.domains.products import service
from commerceflow.domains.products.schemas import ProductChanges, ProductInput, ProductView
from commerceflow.domains.stock.schemas import MovementView, StockCount
from commerceflow.domains.stock.service import is_low, record_count
from commerceflow.models import Product, StockMovement

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=Envelope[list[ProductView]])
def list_products(
    session: SessionDep, _: CurrentUser, paging: PagingDep, low_stock: bool = False
) -> dict[str, Any]:
    """List products by SKU, optionally only those that are running out."""
    statement = select(Product).order_by(Product.sku)
    if low_stock:
        statement = statement.join(Product.stock).where(is_low())
    return wrap_page(paginate(session, statement, paging.limit, paging.offset))


@router.post("", status_code=201, response_model=Envelope[ProductView])
def create_product(details: ProductInput, session: SessionDep, _: ManagerUser) -> dict[str, Any]:
    """Add a product."""
    return wrap(service.create_product(session, details))


@router.patch("/{product_id}", response_model=Envelope[ProductView])
def edit_product(
    product_id: str, changes: ProductChanges, session: SessionDep, user: ManagerUser
) -> dict[str, Any]:
    """Change some fields of a product."""
    product = get_or_404(session, Product, product_id)
    audit.update_record(session, user, product, changes.model_dump(exclude_none=True))
    return wrap(product)


@router.post("/{product_id}/stock", response_model=Envelope[ProductView])
def count_stock(
    product_id: str, count: StockCount, session: SessionDep, user: ManagerUser
) -> dict[str, Any]:
    """Record how many are on the shelf."""
    product = get_or_404(session, Product, product_id)
    record_count(session, product, count)
    audit.record(session, user, "count", product, after=count.model_dump())
    return wrap(product)


@router.get("/{product_id}/stock/movements", response_model=Envelope[list[MovementView]])
def list_movements(
    product_id: str, session: SessionDep, _: ManagerUser, paging: PagingDep
) -> dict[str, Any]:
    """List what changed the number on the shelf, newest first."""
    statement = (
        select(StockMovement)
        .where(StockMovement.product_id == product_id)
        .order_by(StockMovement.created_at.desc(), StockMovement.id)
    )
    return wrap_page(paginate(session, statement, paging.limit, paging.offset))
