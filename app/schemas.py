from datetime import datetime
from decimal import Decimal
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Money = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class ItemData(BaseModel):
    model_config = ConfigDict(extra='forbid')
    sku: Short
    slug: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200, pattern=r'^[a-z0-9]+(?:-[a-z0-9]+)*$')]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=250)]
    brand: Short
    category: Short
    description: str = ''
    specifications: dict[str, str] = Field(default_factory=dict)
    source_url: str | None = None
    source_currency: Annotated[str, StringConstraints(pattern=r'^[A-Z]{3}$')] | None = None
    source_sale_price: Money | None = None
    source_list_price: Money | None = None
    price_uah: Money | None = None
    stock: Annotated[int, Field(ge=0, le=2147483647)] | None = None
    image: str | None = None
    source_image_url: str | None = None


class ItemRead(ItemData):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


class BulkUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: int = Field(gt=0)
    item: ItemData
