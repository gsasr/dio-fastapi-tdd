from datetime import datetime
from decimal import Decimal
from typing import Annotated, Self
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictBool, StringConstraints, model_validator


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Quantity = Annotated[int, Field(strict=True, ge=0)]
Price = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2, allow_inf_nan=False)]


class ProductIn(BaseModel):
    model_config = ConfigDict(extra='forbid')

    name: Name
    quantity: Quantity
    price: Price
    status: StrictBool


class ProductOut(ProductIn):
    id: UUID
    created_at: datetime
    updated_at: datetime


class ProductPatch(BaseModel):
    model_config = ConfigDict(extra='forbid')

    name: Name | None = None
    quantity: Quantity | None = None
    price: Price | None = None
    status: StrictBool | None = None
    updated_at: AwareDatetime | None = None

    @model_validator(mode='after')
    def require_non_null_fields(self) -> Self:
        updates = self.model_dump(exclude_unset=True)
        if not updates or any(value is None for value in updates.values()):
            raise ValueError('Informe pelo menos um campo e use apenas valores não nulos.')
        return self
