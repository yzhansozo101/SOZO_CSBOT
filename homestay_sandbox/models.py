from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional


def _copy_list(values: Optional[List[str]]) -> List[str]:
    return list(values or [])


@dataclass(frozen=True)
class Listing:
    id: str
    title: str
    category: str
    city: str
    district: Optional[str]
    summary: str
    cover_image: Optional[str]
    gallery_images: List[str]
    tags: List[str]
    geo_summary: Optional[str]
    is_active: int
    created_at: str
    updated_at: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class RoomType:
    id: str
    listing_id: str
    name: str
    occupancy: int
    bed_configuration: str
    nightly_price_cents: int
    inventory_status: str
    amenities: List[str]
    feature_notes: Optional[str]
    created_at: str
    updated_at: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ListingPolicy:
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
    created_at: str
    updated_at: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Guest:
    id: str
    display_name: str
    slack_identity: str
    persona_notes: Optional[str]
    is_active: int
    created_at: str
    updated_at: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Booking:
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
    created_at: str
    updated_at: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Incident:
    id: str
    booking_id: str
    type: str
    severity: str
    status: str
    detail_summary: str
    operational_action: Optional[str]
    sla_note: Optional[str]
    created_at: str
    updated_at: str
    resolved_at: Optional[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Scenario:
    id: str
    listing_id: str
    booking_id: str
    guest_id: str
    title: str
    stage: str
    prompt_examples: List[str]
    known_facts: List[str]
    expected_behavior: str
    escalation_required: int
    created_at: str
    updated_at: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ProcessedEvent:
    event_id: str
    source: str
    event_type: str
    payload_json: str
    status: str
    created_at: str
    updated_at: str
    processed_at: Optional[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

