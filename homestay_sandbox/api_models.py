from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class ListingListItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    title: str
    category: str
    city: str
    district: Optional[str] = None
    summary: str
    cover_image: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    room_type_count: int
    lowest_nightly_price_cents: Optional[int] = None


class ListListingsResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    items: list[ListingListItem]
    total: int


class ListingPolicyModel(BaseModel):
    model_config = ConfigDict(extra="ignore")

    listing_id: str
    check_in_time: str
    check_out_time: str
    early_check_in_rule: str
    cancellation_rule: str
    pet_rule: str
    breakfast_rule: str
    parking_rule: str
    invoice_rule: str
    deposit_rule: str
    quiet_hours: str


class RoomTypeModel(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    listing_id: str
    name: str
    occupancy: int
    bed_configuration: str
    nightly_price_cents: int
    inventory_status: str
    amenities: list[str] = Field(default_factory=list)
    feature_notes: Optional[str] = None


class BookingModel(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    guest_id: str
    listing_id: str
    room_type_id: str
    stay_start_date: str
    stay_end_date: str
    guest_count: int
    payment_status: str
    booking_status: str
    stay_stage: str
    access_status: str
    guest_display_name: Optional[str] = None
    room_type_name: Optional[str] = None


class IncidentModel(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    booking_id: str
    type: str
    severity: str
    status: str
    detail_summary: str
    operational_action: Optional[str] = None
    sla_note: Optional[str] = None
    guest_id: Optional[str] = None
    listing_id: Optional[str] = None
    stay_stage: Optional[str] = None


class ScenarioModel(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    listing_id: str
    booking_id: str
    guest_id: str
    title: str
    stage: str
    prompt_examples: list[str] = Field(default_factory=list)
    known_facts: list[str] = Field(default_factory=list)
    expected_behavior: str
    escalation_required: int
    guest_display_name: Optional[str] = None
    listing_title: Optional[str] = None
    booking_stage: Optional[str] = None
    slack_identity: Optional[str] = None


class ListingDetailResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    title: str
    category: str
    city: str
    district: Optional[str] = None
    summary: str
    cover_image: Optional[str] = None
    gallery_images: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    geo_summary: Optional[str] = None
    is_active: int
    created_at: str
    updated_at: str
    policy: Optional[ListingPolicyModel] = None
    room_types: list[RoomTypeModel] = Field(default_factory=list)
    bookings: list[BookingModel] = Field(default_factory=list)
    incidents: list[IncidentModel] = Field(default_factory=list)
    scenarios: list[ScenarioModel] = Field(default_factory=list)


class ApiErrorBody(BaseModel):
    model_config = ConfigDict(extra="ignore")

    code: str
    message: str
    details: Optional[dict[str, Any]] = None
    trace_id: str


class ApiErrorResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    error: ApiErrorBody


def build_api_error_response(
    *,
    code: str,
    message: str,
    trace_id: str,
    details: Optional[dict[str, Any]] = None,
) -> ApiErrorResponse:
    return ApiErrorResponse(
        error=ApiErrorBody(
            code=code,
            message=message,
            details=details,
            trace_id=trace_id,
        )
    )
