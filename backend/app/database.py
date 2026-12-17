from sqlalchemy.orm import sessionmaker ,DeclarativeBase,Mapped, mapped_column
from sqlalchemy import create_engine ,DateTime
from app.config import settings
from datetime import datetime

engine = create_engine(settings.DATABASE_URL, echo=False, future=True)
session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = session_local()
    try:
        yield db
    finally:
        db.close()

class Base(DeclarativeBase):
    id: Mapped[int] = mapped_column(primary_key=True,autoincrement=True,comment="主键ID" )
    create_time: Mapped[DateTime] = mapped_column(DateTime, default=datetime.now, comment="创建时间")
    update_time: Mapped[DateTime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")
    