

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from app.config import UPLOAD_DIR
from app.models.user import User
from app.models.ai_level import AiLevel
import logging
from app.models.lab import Gym
from app.models.equipment import FitnessEquipment
from app.models.reservation import Reservation
from app.models.cuisine import Cuisine
from app.models.course import Course
from app.models.schedule import Schedule
from app.models.study_plan import StudyPlan
from app.models.goal import Goal
from app.models.task import Task
from app.models.chat_history import ChatHistory
from app.models.chat_summary import ChatSummary
from app.database import engine, Base
from app.api import api
from starlette.middleware.cors import CORSMiddleware
from app.commmon.exceptions import (
    BusinessException,
    business_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    generic_exception_handler
)

logging.basicConfig(
    level = logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s"
)

Base.metadata.create_all(bind=engine) #自动创建数据表

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api)


app.add_exception_handler(BusinessException, business_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

@app.get("/")
def read_root():
    return {"Hello": "World"}  