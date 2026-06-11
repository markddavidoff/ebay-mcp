from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Money(BaseModel):
    model_config = ConfigDict(extra="ignore")
    value: str
    currency: str


class Seller(BaseModel):
    model_config = ConfigDict(extra="ignore")
    username: str | None = None
    feedback_score: int | None = Field(default=None, alias="feedbackScore")
    feedback_percentage: str | None = Field(default=None, alias="feedbackPercentage")


class ItemLocation(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)
    country: str | None = None
    postal_code: str | None = Field(default=None, alias="postalCode")


class ShippingOption(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)
    shipping_cost: Money | None = Field(default=None, alias="shippingCost")
    shipping_cost_type: str | None = Field(default=None, alias="shippingCostType")


class Category(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)
    category_id: str | None = Field(default=None, alias="categoryId")
    category_name: str | None = Field(default=None, alias="categoryName")


class ListingSummary(BaseModel):
    """One result from item_summary/search."""
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    item_id: str = Field(alias="itemId")
    legacy_item_id: str | None = Field(default=None, alias="legacyItemId")
    title: str
    price: Money
    condition: str | None = None
    condition_id: str | None = Field(default=None, alias="conditionId")
    seller: Seller | None = None
    top_rated_buying_experience: bool | None = Field(default=None, alias="topRatedBuyingExperience")
    item_location: ItemLocation | None = Field(default=None, alias="itemLocation")
    shipping_options: list[ShippingOption] = Field(default_factory=list, alias="shippingOptions")
    buying_options: list[str] = Field(default_factory=list, alias="buyingOptions")
    item_end_date: str | None = Field(default=None, alias="itemEndDate")
    categories: list[Category] = Field(default_factory=list)
    bid_count: int | None = Field(default=None, alias="bidCount")
    current_bid_price: Money | None = Field(default=None, alias="currentBidPrice")
    image_url: str | None = None  # flattened from image.imageUrl
    item_web_url: str = Field(alias="itemWebUrl")

    @classmethod
    def from_api(cls, raw: dict) -> "ListingSummary":
        flat = dict(raw)
        if (img := raw.get("image")) and isinstance(img, dict):
            flat["image_url"] = img.get("imageUrl")
        return cls.model_validate(flat)


class ItemDetail(BaseModel):
    """Single-item detail from item/{itemId}."""
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    item_id: str = Field(alias="itemId")
    title: str
    short_description: str | None = Field(default=None, alias="shortDescription")
    description: str | None = None
    price: Money
    condition: str | None = None
    condition_id: str | None = Field(default=None, alias="conditionId")
    seller: Seller | None = None
    top_rated_buying_experience: bool | None = Field(default=None, alias="topRatedBuyingExperience")
    item_location: ItemLocation | None = Field(default=None, alias="itemLocation")
    item_end_date: str | None = Field(default=None, alias="itemEndDate")
    estimated_availabilities: list[dict] = Field(default_factory=list, alias="estimatedAvailabilities")
    image_url: str | None = None
    additional_images: list[str] = Field(default_factory=list, alias="additionalImages")
    item_web_url: str = Field(alias="itemWebUrl")
    categories: list[Category] = Field(default_factory=list)

    @classmethod
    def from_api(cls, raw: dict) -> "ItemDetail":
        flat = dict(raw)
        if (img := raw.get("image")) and isinstance(img, dict):
            flat["image_url"] = img.get("imageUrl")
        if "additionalImages" in raw:
            flat["additionalImages"] = [
                ai.get("imageUrl")
                for ai in raw["additionalImages"]
                if isinstance(ai, dict) and ai.get("imageUrl")
            ]
        return cls.model_validate(flat)


SortMode = Literal["price", "-price", "newlyListed", "endingSoonest", "distance"]
ConditionFilter = Literal["NEW", "USED", "UNSPECIFIED"]
