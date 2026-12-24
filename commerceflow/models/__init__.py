"""Every database table. Importing this package registers them all for migrations."""

from commerceflow.models.audit import AuditLog
from commerceflow.models.crm import Lead, LeadStage, Task, TaskStatus
from commerceflow.models.customer import Customer, CustomerIdentifier
from commerceflow.models.identity import Role, User
from commerceflow.models.ingestion import EventStatus, ImportJob, ImportStatus, SourceEvent
from commerceflow.models.order import Order, OrderItem, OrderStatus
from commerceflow.models.product import Product

__all__ = [
    "AuditLog",
    "Customer",
    "CustomerIdentifier",
    "EventStatus",
    "ImportJob",
    "ImportStatus",
    "Lead",
    "LeadStage",
    "Order",
    "OrderItem",
    "OrderStatus",
    "Product",
    "Role",
    "SourceEvent",
    "Task",
    "TaskStatus",
    "User",
]
