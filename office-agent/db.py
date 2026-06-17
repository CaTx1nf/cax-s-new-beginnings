"""数据库初始化"""

import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config import DB_URL, DB_PATH
from models import Base

logger = logging.getLogger(__name__)

engine = create_engine(DB_URL, echo=False)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    logger.info("数据库初始化完成: %s", DB_URL)


def get_session():
    return SessionLocal()
