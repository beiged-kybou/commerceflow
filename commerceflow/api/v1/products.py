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
from commerceflow.models import Product

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=Envelope[list[ProductView]])
def list_products(session: SessionDep, _: CurrentUser, paging: PagingDep) -> dict[str, Any]:
    """List products by SKU."""
    statement = select(Product).order_by(Product.sku)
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
