import os
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, SQLModel, create_engine, select
from typing import List
from models import Payment, PaymentCreate, PaymentUpdate, PaymentStatus
from prometheus_fastapi_instrumentator import Instrumentator

# Try to use PostgreSQL from env vars first, fallback to SQLite
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    # Build PostgreSQL URL from Spring Boot style env vars if available
    host = os.getenv("SPRING_DATASOURCE_URL", "").replace("jdbc:postgresql://", "").split("/")[0]
    if host and ":" in host:
        host, port = host.split(":")
        db_name = os.getenv("SPRING_DATASOURCE_URL", "").split("/")[-1]
        username = os.getenv("SPRING_DATASOURCE_USERNAME", "postgres")
        password = os.getenv("SPRING_DATASOURCE_PASSWORD", "password")
        DATABASE_URL = f"postgresql://{username}:{password}@{host}:{port}/{db_name}"
    else:
        # Fallback to SQLite for local development
        DATABASE_URL = "sqlite:///./payments.db"

engine = create_engine(DATABASE_URL, echo=True)

app = FastAPI(title="QuickKart Payment Service", version="1.0.0")

Instrumentator().instrument(app).expose(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def create_db_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


@app.on_event("startup")
def on_startup():
    create_db_tables()


@app.get("/api/payments", response_model=List[Payment])
def get_all_payments(session: Session = Depends(get_session)):
    return session.exec(select(Payment)).all()


@app.get("/api/payments/{payment_id}", response_model=Payment)
def get_payment(payment_id: int, session: Session = Depends(get_session)):
    payment = session.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    return payment


@app.get("/api/payments/order/{order_id}", response_model=Payment)
def get_payment_by_order(order_id: int, session: Session = Depends(get_session)):
    payment = session.exec(
        select(Payment).where(Payment.order_id == order_id)
    ).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found for order")
    return payment


@app.post("/api/payments", response_model=Payment, status_code=201)
def create_payment(payment: PaymentCreate, session: Session = Depends(get_session)):
    db_payment = Payment.from_orm(payment)
    session.add(db_payment)
    session.commit()
    session.refresh(db_payment)
    return db_payment


@app.patch("/api/payments/{payment_id}", response_model=Payment)
def update_payment(
    payment_id: int,
    update_data: PaymentUpdate,
    session: Session = Depends(get_session),
):
    payment = session.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    update_dict = update_data.dict(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(payment, key, value)
    session.add(payment)
    session.commit()
    session.refresh(payment)
    return payment


@app.post("/api/payments/{payment_id}/refund", response_model=Payment)
def refund_payment(payment_id: int, session: Session = Depends(get_session)):
    payment = session.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    if payment.status != PaymentStatus.SUCCESS:
        raise HTTPException(status_code=400, detail="Only successful payments can be refunded")
    payment.status = PaymentStatus.REFUNDED
    session.add(payment)
    session.commit()
    session.refresh(payment)
    return payment


@app.get("/health")
def health():
    return {"status": "ok", "service": "payment-service"}
