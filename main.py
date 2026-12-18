from contextlib import asynccontextmanager
import os
from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from store.products import Products, ProductInsertError, ProductNotFound
from store.schemas import Price, ProductIn, ProductOut, ProductPatch


def create_app(collection=None):
    @asynccontextmanager
    async def lifespan(app):
        if collection is not None:
            app.state.products = Products(collection)
            yield
            return
        uri = os.getenv('STORE_MONGO_URI', 'mongodb://127.0.0.1:27017')
        db = os.getenv('STORE_MONGO_DB', 'store')
        with MongoClient(uri, serverSelectionTimeoutMS=5000, tz_aware=True) as client:
            app.state.products = Products(client[db].products)
            yield

    app = FastAPI(title='Store API | Desafio DIO', lifespan=lifespan)

    @app.exception_handler(ProductNotFound)
    async def missing(_request: Request, error: ProductNotFound):
        return JSONResponse({'detail': str(error)}, status_code=404)

    @app.exception_handler(ProductInsertError)
    async def insert_error(_request: Request, error: ProductInsertError):
        return JSONResponse({'detail': str(error)}, status_code=500)

    @app.exception_handler(PyMongoError)
    async def database_error(_request: Request, _error: PyMongoError):
        return JSONResponse({'detail': 'Não foi possível acessar os produtos.'}, status_code=500)

    @app.post('/products', response_model=ProductOut, status_code=201)
    def create(product: ProductIn, response: Response, request: Request):
        created = request.app.state.products.create(product)
        response.headers['Location'] = f'/products/{created.id}'
        return created

    @app.get('/products', response_model=list[ProductOut])
    def list_products(
        request: Request,
        min_price: Annotated[Price | None, Query()] = None,
        max_price: Annotated[Price | None, Query()] = None,
    ):
        if min_price is not None and max_price is not None and min_price >= max_price:
            raise HTTPException(422, 'min_price deve ser menor do que max_price.')
        return request.app.state.products.list(min_price, max_price)

    @app.get('/products/{product_id}', response_model=ProductOut)
    def get(product_id: UUID, request: Request):
        return request.app.state.products.get(product_id)

    @app.patch('/products/{product_id}', response_model=ProductOut)
    def patch(product_id: UUID, updates: ProductPatch, request: Request):
        return request.app.state.products.patch(product_id, updates)

    @app.delete('/products/{product_id}', status_code=204)
    def delete(product_id: UUID, request: Request):
        request.app.state.products.delete(product_id)
        return Response(status_code=204)

    return app


app = create_app()
