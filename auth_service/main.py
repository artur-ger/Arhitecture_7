import os
import re
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Response
from jose import jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, declarative_base, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@postgres:5432/auth_posts_db"
)
JWT_SECRET = os.getenv("JWT_SECRET", "change_me_please")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
TOKEN_EXPIRE_MINUTES = int(os.getenv("TOKEN_EXPIRE_MINUTES", "60"))

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, nullable=False, index=True)
    password = Column(String, nullable=False)


class RegisterRequest(BaseModel):
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    token: str


app = FastAPI(title="Auth Service")


def is_valid_email(email: str) -> bool:
    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    return re.match(pattern, email) is not None


def is_strong_password(password: str) -> bool:
    if len(password) < 8:
        return False
    has_upper = any(ch.isupper() for ch in password)
    has_lower = any(ch.islower() for ch in password)
    has_digit = any(ch.isdigit() for ch in password)
    return has_upper and has_lower and has_digit


def build_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "user_id": user_id,
        "exp": now + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)


@app.post("/register", status_code=201)
def register(data: RegisterRequest) -> Response:
    if not is_valid_email(data.email):
        return Response(status_code=400)

    if not is_strong_password(data.password):
        return Response(status_code=400)

    hashed_password = pwd_context.hash(data.password)

    with SessionLocal() as session:
        existing = session.scalar(select(User).where(User.email == data.email))
        if existing is not None:
            return Response(status_code=400)

        session.add(User(email=data.email, password=hashed_password))
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            return Response(status_code=400)

    return Response(status_code=201)


@app.post("/login", response_model=LoginResponse)
def login(data: LoginRequest, response: Response) -> LoginResponse | Response:
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.email == data.email))

    if user is None:
        return Response(status_code=401)

    if not pwd_context.verify(data.password, user.password):
        return Response(status_code=401)

    token = build_token(user.id)
    response.status_code = 200
    return LoginResponse(token=token)
