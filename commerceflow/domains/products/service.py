"""Creates and looks up products."""

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from commerceflow.core.errors import ConflictError, DomainError
from commerceflow.domains.products.schemas import ProductInput
from commerceflow.models import Product


def find_by_sku(session: Session, sku: str) -> Product | None:
    """Return the product with this SKU, if there is one."""
    return session.scalar(select(Product).where(Product.sku == sku))


def create_product(session: Session, details: ProductInput) -> Product:
    """Add a product whose SKU is not taken."""
    if find_by_sku(session, details.sku):
        raise ConflictError("sku_taken", f"SKU {details.sku} already exists.")
    product = Product(**details.model_dump())
    session.add(product)
    session.flush()
    return product


def products_by_sku(session: Session, skus: Iterable[str]) -> dict[str, Product]:
    """Load products for a set of SKUs, naming every SKU that is unknown."""
    wanted = set(skus)
    found = {p.sku: p for p in session.scalars(select(Product).where(Product.sku.in_(wanted)))}
    missing = sorted(wanted - found.keys())
    if missing:
        raise DomainError("unknown_sku", f"Add these products first: {', '.join(missing)}.")
    return found
