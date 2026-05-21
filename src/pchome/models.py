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
    """Product button/availability info from /ecshop/prodapi/v2/prod."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="Id")
    button_type: str = ""  # not present in current API; kept for DB compat
    sale_status: int = 0  # derived from isArrival24h (1=ships in 24h, 0=unavailable)
    price: int = 0
    origin_price: int = 0
    qty: int = Field(alias="Qty", default=0)
    is_pre_order_24h: bool = Field(alias="isPreOrder24h", default=False)

    @model_validator(mode="before")
    @classmethod
    def _normalise(cls, data: object) -> object:
        if isinstance(data, dict):
            data = dict(data)
            # Strip variant suffix from Id ("DYAJ2X-1900J84C5-000" → "DYAJ2X-1900J84C5")
            if isinstance(data.get("Id"), str):
                raw_id: str = data["Id"]
                if len(raw_id) > 4 and raw_id[-4] == "-" and raw_id[-3:].isdigit():
                    data["Id"] = raw_id[:-4]
            # Derive sale_status from isArrival24h when SaleStatus is absent
            if "SaleStatus" not in data:
                data["SaleStatus"] = int(bool(data.get("isArrival24h", 0)))
            raw_price = data.get("Price")
            if isinstance(raw_price, dict):
                data["price"] = raw_price.get("P", 0)
                data["origin_price"] = raw_price.get("M", 0)
        return data


class ProductSpec(BaseModel):
    """Product spec/detail info."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="Id")
    name: str = Field(alias="Name")
    is_pre_order_24h: bool = Field(alias="isPreOrder24h")
