from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from homestay_sandbox.api_models import (
    ListingListItem,
    ListingDetailResponse,
    ListListingsResponse,
    build_api_error_response,
)
from homestay_sandbox.services.trace import get_trace_id

router = APIRouter(prefix="/api/v1")


def _repository(request: Request):
    return request.app.state.repository


@router.get("/listings", response_model=ListListingsResponse)
def list_listings(request: Request):
    repository = _repository(request)
    listings = repository.list_listings()
    return ListListingsResponse(
        items=[ListingListItem.model_validate(listing) for listing in listings],
        total=len(listings),
    )


@router.get("/listings/{listing_id}", response_model=ListingDetailResponse)
def get_listing_detail(request: Request, listing_id: str):
    repository = _repository(request)
    trace_id = get_trace_id(request)
    listing = repository.get_listing_detail(listing_id)
    if listing is None:
        return JSONResponse(
            status_code=404,
            content=build_api_error_response(
                code="not_found",
                message="Listing not found",
                trace_id=trace_id,
            ).model_dump(),
        )

    return ListingDetailResponse.model_validate(listing)
