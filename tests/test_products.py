from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

from bson import Decimal128
from pymongo.errors import PyMongoError
import pytest

from store.products import Products, ProductInsertError, ProductNotFound
from store.schemas import ProductIn, ProductPatch


def test_insert_error_preserves_original_exception_for_diagnostics():
    collection = Mock()
    failure = PyMongoError('details from storage')
    collection.insert_one.side_effect = failure
    product = ProductIn(name='Monitor', quantity=1, price='5.10', status=True)
    with pytest.raises(ProductInsertError) as error:
        Products(collection).create(product)
    assert error.value.__cause__ is failure
    written = collection.insert_one.call_args.args[0]
    assert written['price'] == Decimal128('5.10')


def test_patch_without_match_raises_domain_error_and_uses_atomic_update():
    collection = Mock()
    collection.find_one_and_update.return_value = None
    product_id = uuid4()
    with pytest.raises(ProductNotFound):
        Products(collection).patch(product_id, ProductPatch(quantity=0))
    query, update = collection.find_one_and_update.call_args.args
    assert query == {'_id': str(product_id)}
    assert update['$set']['quantity'] == 0
    assert update['$set']['updated_at'].tzinfo is not None


def test_list_passes_strict_decimal_bounds_to_mongo():
    collection = Mock()
    collection.find.return_value.sort.return_value = []
    assert Products(collection).list(Decimal('5000'), Decimal('8000')) == []
    collection.find.assert_called_once_with({'price': {'$gt': Decimal128('5000'), '$lt': Decimal128('8000')}})
