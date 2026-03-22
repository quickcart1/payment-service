from typing import Optional
from enum import Enum
from sqlmodel import Field, SQLModel


class PaymentMethod(str, Enum):
    CREDIT_CARD = "CREDIT_CARD"
    DEBIT_CARD = "DEBIT_CARD"
    UPI = "UPI"
    NET_BANKING = "NET_BANKING"
    WALLET = "WALLET"


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"


class PaymentBase(SQLModel):
    order_id: int
    user_id: int
    amount: float
    method: PaymentMethod
    status: Optional[PaymentStatus] = PaymentStatus.PENDING
    transaction_id: Optional[str] = None


class Payment(PaymentBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)


class PaymentCreate(PaymentBase):
    pass


class PaymentUpdate(SQLModel):
    status: Optional[PaymentStatus] = None
    transaction_id: Optional[str] = None
