"""Every database table. Importing this package registers them all for migrations."""

from commerceflow.models.audit import AuditLog
from commerceflow.models.conversation import (
    Conversation,
    ConversationStatus,
    Direction,
    Message,
)
from commerceflow.models.crm import (
    Activation,
    ActivationStage,
    Lead,
    LeadStage,
    Task,
    TaskStatus,
)
from commerceflow.models.customer import Customer, CustomerIdentifier
from commerceflow.models.delivery import Delivery
from commerceflow.models.identity import Role, SignInFailure, User
from commerceflow.models.ingestion import EventStatus, ImportJob, ImportStatus, SourceEvent
from commerceflow.models.order import Order, OrderItem, OrderStatus
from commerceflow.models.payment import Payment, PaymentKind, PaymentMethod, PaymentStatus
from commerceflow.models.product import Product
from commerceflow.models.stock import StockLevel, StockMovement

__all__ = [
    "Activation",
    "ActivationStage",
    "AuditLog",
    "Conversation",
    "ConversationStatus",
    "Customer",
    "CustomerIdentifier",
    "Delivery",
    "Direction",
    "EventStatus",
    "ImportJob",
    "ImportStatus",
    "Lead",
    "LeadStage",
    "Message",
    "Order",
    "OrderItem",
    "OrderStatus",
    "Payment",
    "PaymentKind",
    "PaymentMethod",
    "PaymentStatus",
    "Product",
    "Role",
    "SignInFailure",
    "SourceEvent",
    "StockLevel",
    "StockMovement",
    "Task",
    "TaskStatus",
    "User",
]
