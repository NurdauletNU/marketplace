

from fastapi import FastAPI

from src.db.main import init_db
from src.db import models  # noqa: F401  (регистрирует таблицы в metadata)



version = "v1.0.0"

description = "This is a marketplace API for managing products, orders, and users."




app = FastAPI(
    title="Marketplace API",
    description=description,
    version=version,
    
)



