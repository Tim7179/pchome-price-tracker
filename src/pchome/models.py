"""Pydantic v2 models for PChome API responses."""

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProductSummary(BaseModel):
    """Product summary from search results."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="Id")
    name: str
    price: int
    category_id: str = Field(alias="cateId", default="")


class ProductButton(BaseModel):
    """Product button/availability info."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="Id")
    button_type: str = Field(alias="ButtonType")
    sale_status: int = Field(alias="SaleStatus")
    price: int = 0
    origin_price: int = 0
    qty: int = Field(alias="Qty")
    is_pre_order_24h: bool = Field(alias="isPreOrder24h")

    @model_validator(mode="before")
    @classmethod
    def extract_price(cls, data: object) -> object:
        if isinstance(data, dict):
            raw_price = data.get("Price")
            if isinstance(raw_price, dict):
                data = dict(data)
                data["price"] = raw_price.get("P", 0)
                data["origin_price"] = raw_price.get("M", 0)
        return data


class ProductSpec(BaseModel):
    """Product spec/detail info."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="Id")
    name: str = Field(alias="Name")
    is_pre_order_24h: bool = Field(alias="isPreOrder24h")
