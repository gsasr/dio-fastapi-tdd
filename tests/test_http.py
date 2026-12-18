from datetime import datetime, timezone
import os
from uuid import uuid4

from fastapi.testclient import TestClient
from pymongo import MongoClient
from pymongo.errors import PyMongoError
import pytest

from store.main import create_app


BODY = {'name': 'Monitor', 'quantity': 5, 'price': '6500.25', 'status': True}


@pytest.fixture
def client():
    uri = os.getenv('STORE_MONGO_URI', 'mongodb://127.0.0.1:27017')
    db_name = f'store_test_{uuid4().hex}'
    with MongoClient(uri, serverSelectionTimeoutMS=5000) as mongo:
        mongo.admin.command('ping')
        try:
            with TestClient(create_app(mongo[db_name].products)) as api:
                yield api
        finally:
            mongo.drop_database(db_name)


def test_product_lifecycle(client):
    created = client.post('/products', json=BODY)
    assert created.status_code == 201, created.text
    item = created.json()
    location = created.headers['Location']
    assert client.get(location).json() == item
    patched = client.patch(location, json={'quantity': 0, 'status': False})
    assert patched.status_code == 200, patched.text
    assert patched.json()['quantity'] == 0 and patched.json()['status'] is False
    before = datetime.fromisoformat(item['created_at'])
    after = datetime.fromisoformat(patched.json()['updated_at'])
    assert before <= after <= datetime.now(timezone.utc)
    assert patched.json()['name'] == item['name']
    assert patched.json()['price'] == item['price']
    assert patched.json()['created_at'] == item['created_at']
    manual = client.patch(location, json={'updated_at': '2027-01-02T08:00:00-03:00'})
    assert manual.status_code == 200, manual.text
    assert datetime.fromisoformat(manual.json()['updated_at']) == datetime.fromisoformat('2027-01-02T11:00:00Z')
    deleted = client.delete(location)
    assert deleted.status_code == 204 and deleted.content == b''
    assert client.get(location).status_code == 404
    assert client.delete(location).status_code == 404


def test_patch_missing_product_has_readable_error(client):
    result = client.patch(f'/products/{uuid4()}', json={'quantity': 1})
    assert result.status_code == 404
    assert result.json() == {'detail': 'Produto não encontrado.'}


def test_price_range_is_open_on_both_sides(client):
    for price in ['4999.99', '5000', '5000.01', '6500', '7999.99', '8000', '8000.01']:
        assert client.post('/products', json=BODY | {'name': price, 'price': price}).status_code == 201
    result = client.get('/products', params={'min_price': '5000', 'max_price': '8000'})
    assert result.status_code == 200, result.text
    assert {p['name'] for p in result.json()} == {'5000.01', '6500', '7999.99'}
    assert client.get('/products', params={'min_price': '8000', 'max_price': '5000'}).status_code == 422


def test_invalid_prices_and_empty_patch_return_validation_errors(client):
    assert client.post('/products', json=BODY | {'price': '-1'}).status_code == 422
    assert client.get('/products', params={'min_price': 'NaN'}).status_code == 422
    assert client.patch(f'/products/{uuid4()}', json={}).status_code == 422


def test_insert_failure_returns_controlled_error():
    class BrokenCollection:
        def insert_one(self, document):
            raise PyMongoError('internal details')

    with TestClient(create_app(BrokenCollection())) as api:
        response = api.post('/products', json=BODY)
    assert response.status_code == 500
    assert response.json() == {'detail': 'Não foi possível cadastrar o produto.'}
