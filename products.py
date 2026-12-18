from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from bson import Decimal128
from pymongo import ReturnDocument
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

from store.schemas import ProductIn, ProductOut, ProductPatch


class ProductNotFound(LookupError):
    pass


class ProductInsertError(RuntimeError):
    pass


def mongo_timestamp(value: datetime) -> datetime:
    return value.astimezone(timezone.utc).replace(microsecond=(value.microsecond // 1000) * 1000)


def product_from_document(document: dict) -> ProductOut:
    item = dict(document)
    item['id'] = item.pop('_id')
    item['price'] = item['price'].to_decimal()
    for field in ('created_at', 'updated_at'):
        # MongoDB devolve datetimes UTC sem tzinfo se o cliente usar a configuração padrão.
        item[field] = item[field].replace(tzinfo=timezone.utc)
    return ProductOut.model_validate(item)


class Products:
    def __init__(self, collection: Collection):
        self.collection = collection

    def create(self, product: ProductIn) -> ProductOut:
        document = product.model_dump()
        timestamp = mongo_timestamp(datetime.now(timezone.utc))
        document.update(_id=str(uuid4()), price=Decimal128(document['price']),
                        created_at=timestamp, updated_at=timestamp)
        try:
            self.collection.insert_one(document)
        except PyMongoError as exc:
            raise ProductInsertError('Não foi possível cadastrar o produto.') from exc
        return product_from_document(document)

    def list(self, minimum: Decimal | None, maximum: Decimal | None) -> list[ProductOut]:
        price = {}
        if minimum is not None:
            price['$gt'] = Decimal128(minimum)
        if maximum is not None:
            price['$lt'] = Decimal128(maximum)
        query = {'price': price} if price else {}
        return [product_from_document(item) for item in self.collection.find(query).sort([('name', 1), ('_id', 1)])]

    def get(self, product_id: UUID) -> ProductOut:
        document = self.collection.find_one({'_id': str(product_id)})
        if document is None:
            raise ProductNotFound('Produto não encontrado.')
        return product_from_document(document)

    def patch(self, product_id: UUID, patch: ProductPatch) -> ProductOut:
        changes = patch.model_dump(exclude_unset=True)
        if 'price' in changes:
            changes['price'] = Decimal128(changes['price'])
        changes['updated_at'] = mongo_timestamp(changes.get('updated_at', datetime.now(timezone.utc)))
        document = self.collection.find_one_and_update(
            {'_id': str(product_id)}, {'$set': changes}, return_document=ReturnDocument.AFTER,
        )
        if document is None:
            raise ProductNotFound('Produto não encontrado.')
        return product_from_document(document)

    def delete(self, product_id: UUID) -> None:
        if self.collection.delete_one({'_id': str(product_id)}).deleted_count == 0:
            raise ProductNotFound('Produto não encontrado.')
