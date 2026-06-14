from __future__ import annotations

from decimal import Decimal, InvalidOperation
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
    additional_shipping_cost_per_unit: Money | None = Field(
        default=None, alias="additionalShippingCostPerUnit"
    )
    type: str | None = None
    shipping_carrier_code: str | None = Field(default=None, alias="shippingCarrierCode")
    shipping_service_code: str | None = Field(default=None, alias="shippingServiceCode")
    min_estimated_delivery_date: str | None = Field(
        default=None, alias="minEstimatedDeliveryDate"
    )
    max_estimated_delivery_date: str | None = Field(
        default=None, alias="maxEstimatedDeliveryDate"
    )
    ship_to_locations: dict | None = Field(default=None, alias="shipToLocations")


class ReturnTerms(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)
    returns_accepted: bool | None = Field(default=None, alias="returnsAccepted")
    refund_method: str | None = Field(default=None, alias="refundMethod")
    return_method: str | None = Field(default=None, alias="returnMethod")
    return_period: dict | None = Field(default=None, alias="returnPeriod")
    return_shipping_cost_payer: str | None = Field(
        default=None, alias="returnShippingCostPayer"
    )
    restocking_fee_percentage: str | None = Field(
        default=None, alias="restockingFeePercentage"
    )
    extended_holiday_returns_offered: bool | None = Field(
        default=None, alias="extendedHolidayReturnsOffered"
    )


class MarketingPrice(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)
    original_price: Money | None = Field(default=None, alias="originalPrice")
    discount_amount: Money | None = Field(default=None, alias="discountAmount")
    discount_percentage: str | None = Field(default=None, alias="discountPercentage")
    price_treatment: str | None = Field(default=None, alias="priceTreatment")


class Tax(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)
    tax_jurisdiction: dict | None = Field(default=None, alias="taxJurisdiction")
    tax_type: str | None = Field(default=None, alias="taxType")
    tax_percentage: str | None = Field(default=None, alias="taxPercentage")
    included_in_price: bool | None = Field(default=None, alias="includedInPrice")
    shipping_and_handling_taxed: bool | None = Field(
        default=None, alias="shippingAndHandlingTaxed"
    )
    ebay_collect_and_remit_tax: bool | None = Field(
        default=None, alias="ebayCollectAndRemitTax"
    )


class LocalizedAspect(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)
    type: str | None = None
    name: str | None = None
    value: str | None = None


class Category(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)
    category_id: str | None = Field(default=None, alias="categoryId")
    category_name: str | None = Field(default=None, alias="categoryName")


def _summarize_shipping(
    options: list["ShippingOption"], price: "Money"
) -> tuple["Money | None", bool, "Money | None"]:
    """
    Returns (cheapest_shipping_cost, shipping_cost_resolved, total_landed_price).

    - cheapest_shipping_cost: lowest non-null shipping_cost across options (in
      the price currency; mixed-currency options are skipped).
    - shipping_cost_resolved: True iff every option has either a numeric
      shipping_cost or is local pickup (type "NOT_SHIPPED"). False when any
      CALCULATED option lacks a cost (caller must supply destination context).
      None when there are no shipping options at all.
    - total_landed_price: price + cheapest_shipping_cost when both exist and
      currencies match; otherwise None.
    """
    if not options:
        return None, None, None
    currency = price.currency
    cheapest: Decimal | None = None
    resolved = True
    for opt in options:
        if opt.type == "NOT_SHIPPED":
            continue
        cost = opt.shipping_cost
        if cost is None or cost.value is None:
            resolved = False
            continue
        if cost.currency != currency:
            continue
        try:
            v = Decimal(cost.value)
        except (InvalidOperation, TypeError):
            continue
        if cheapest is None or v < cheapest:
            cheapest = v
    cheapest_money = Money(value=str(cheapest), currency=currency) if cheapest is not None else None
    total_money: Money | None = None
    if cheapest_money is not None:
        try:
            total = Decimal(price.value) + cheapest
            total_money = Money(value=str(total), currency=currency)
        except (InvalidOperation, TypeError):
            total_money = None
    return cheapest_money, resolved, total_money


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
    cheapest_shipping_cost: Money | None = None
    shipping_cost_resolved: bool | None = None
    total_landed_price: Money | None = None

    @classmethod
    def from_api(cls, raw: dict) -> "ListingSummary":
        flat = dict(raw)
        if (img := raw.get("image")) and isinstance(img, dict):
            flat["image_url"] = img.get("imageUrl")
        obj = cls.model_validate(flat)
        cheapest, resolved, total = _summarize_shipping(obj.shipping_options, obj.price)
        obj.cheapest_shipping_cost = cheapest
        obj.shipping_cost_resolved = resolved
        obj.total_landed_price = total
        return obj


class ItemDetail(BaseModel):
    """Single-item detail from item/{itemId}."""
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    item_id: str = Field(alias="itemId")
    legacy_item_id: str | None = Field(default=None, alias="legacyItemId")
    title: str
    subtitle: str | None = None
    short_description: str | None = Field(default=None, alias="shortDescription")
    description: str | None = None
    price: Money
    marketing_price: MarketingPrice | None = Field(default=None, alias="marketingPrice")
    condition: str | None = None
    condition_id: str | None = Field(default=None, alias="conditionId")
    seller: Seller | None = None
    top_rated_buying_experience: bool | None = Field(default=None, alias="topRatedBuyingExperience")
    item_location: ItemLocation | None = Field(default=None, alias="itemLocation")
    item_end_date: str | None = Field(default=None, alias="itemEndDate")
    estimated_availabilities: list[dict] = Field(default_factory=list, alias="estimatedAvailabilities")
    shipping_options: list[ShippingOption] = Field(default_factory=list, alias="shippingOptions")
    return_terms: ReturnTerms | None = Field(default=None, alias="returnTerms")
    taxes: list[Tax] = Field(default_factory=list)
    buying_options: list[str] = Field(default_factory=list, alias="buyingOptions")
    bid_count: int | None = Field(default=None, alias="bidCount")
    current_bid_price: Money | None = Field(default=None, alias="currentBidPrice")
    minimum_price_to_bid: Money | None = Field(default=None, alias="minimumPriceToBid")
    quantity_limit_per_buyer: int | None = Field(default=None, alias="quantityLimitPerBuyer")
    enabled_for_guest_checkout: bool | None = Field(default=None, alias="enabledForGuestCheckout")
    localized_aspects: list[LocalizedAspect] = Field(default_factory=list, alias="localizedAspects")
    brand: str | None = None
    mpn: str | None = None
    gtin: str | None = None
    epid: str | None = None
    color: str | None = None
    material: str | None = None
    size: str | None = None
    image_url: str | None = None
    additional_images: list[str] = Field(default_factory=list, alias="additionalImages")
    item_web_url: str = Field(alias="itemWebUrl")
    item_affiliate_web_url: str | None = Field(default=None, alias="itemAffiliateWebUrl")
    categories: list[Category] = Field(default_factory=list)
    cheapest_shipping_cost: Money | None = None
    shipping_cost_resolved: bool | None = None
    total_landed_price: Money | None = None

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
        obj = cls.model_validate(flat)
        cheapest, resolved, total = _summarize_shipping(obj.shipping_options, obj.price)
        obj.cheapest_shipping_cost = cheapest
        obj.shipping_cost_resolved = resolved
        obj.total_landed_price = total
        return obj


SortMode = Literal["price", "-price", "newlyListed", "endingSoonest", "distance"]
ConditionFilter = Literal["NEW", "USED", "UNSPECIFIED"]
