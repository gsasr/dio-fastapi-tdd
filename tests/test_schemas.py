from decimal import Decimal

import pytest
from pydantic import ValidationError

from store.schemas import ProductIn, ProductPatch


PRODUCT = {'name': 'Monitor', 'quantity': 3, 'price': '6300.55', 'status': True}


def test_price_preserves_cents_and_name_is_trimmed():
    item = ProductIn.model_validate(PRODUCT | {'name': ' Monitor '})
    assert item.price == Decimal('6300.55')
    assert item.name == 'Monitor'


@pytest.mark.parametrize('change', [
    {'quantity': -1}, {'quantity': '3'}, {'price': '3.001'}, {'price': '-1'},
    {'price': 'Infinity'}, {'name': '  '}, {'status': 'true'}, {'unexpected': 1},
])
def test_invalid_input_is_rejected(change):
    with pytest.raises(ValidationError):
        ProductIn.model_validate(PRODUCT | change)


@pytest.mark.parametrize('change', [{}, {'price': None}, {'updated_at': '2027-01-01T12:00:00'}])
def test_invalid_patch_is_rejected(change):
    with pytest.raises(ValidationError):
        ProductPatch.model_validate(change)


def test_patch_preserves_explicit_false_and_zero():
    patch = ProductPatch.model_validate({'quantity': 0, 'status': False})
    assert patch.model_dump(exclude_unset=True) == {'quantity': 0, 'status': False}
