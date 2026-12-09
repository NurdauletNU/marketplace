from fastapi import FastAPI


version = "v1.0.0"

description = "This is a marketplace API for managing products, orders, and users."

app = FastAPI(
    title="Marketplace API",
    description=description,
    version=version,
)



