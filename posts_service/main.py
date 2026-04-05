import os
from datetime import datetime, timezone

from fastapi import FastAPI, Header, Response
from jose import ExpiredSignatureError, JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import Column, DateTime, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@postgres:5432/auth_posts_db"
)
JWT_SECRET = os.getenv("JWT_SECRET", "change_me_please")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


class MessageCreateRequest(BaseModel):
    message: str


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    time = Column(DateTime(timezone=True), nullable=False)
    message = Column(String, nullable=False)


app = FastAPI(title="Posts Service")


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)


def extract_user_id(authorization: str | None) -> int | Response:
    if authorization is None or not authorization.startswith("Bearer "):
        return Response(status_code=400)

    token = authorization.replace("Bearer ", "", 1).strip()

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except ExpiredSignatureError:
        return Response(status_code=401)
    except JWTError:
        return Response(status_code=400)

    user_id = payload.get("user_id")
    if not isinstance(user_id, int):
        return Response(status_code=400)

    return user_id


@app.post("/messages", status_code=201)
def create_message(
    data: MessageCreateRequest,
    authorization: str | None = Header(default=None),
) -> Response:
    user_id = extract_user_id(authorization)
    if isinstance(user_id, Response):
        return user_id

    with SessionLocal() as session:
        session.add(
            Message(
                user_id=user_id,
                time=datetime.now(timezone.utc),
                message=data.message,
            )
        )
        session.commit()

    return Response(status_code=201)
