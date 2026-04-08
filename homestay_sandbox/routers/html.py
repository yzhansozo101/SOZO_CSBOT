from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

router = APIRouter()


def _repository(request: Request):
    return request.app.state.repository


def _templates(request: Request):
    return request.app.state.templates


@router.get("/", include_in_schema=False)
def index():
    return RedirectResponse(url="/discover", status_code=302)


@router.get("/discover")
def discover(request: Request):
    repository = _repository(request)
    templates = _templates(request)
    listings = repository.list_listings()
    category_counts = {}
    for listing in listings:
        category_counts[listing["category"]] = category_counts.get(listing["category"], 0) + 1

    return templates.TemplateResponse(
        request,
        "discover.html",
        {
            "request": request,
            "app_name": request.app.state.settings.app_name,
            "listings": listings,
            "category_counts": category_counts,
        },
    )


@router.get("/listing/{listing_id}")
def listing_detail(request: Request, listing_id: str):
    repository = _repository(request)
    templates = _templates(request)
    listing = repository.get_listing_detail(listing_id)
    if listing is None:
        raise HTTPException(status_code=404, detail="Listing not found")

    return templates.TemplateResponse(
        request,
        "listing_detail.html",
        {
            "request": request,
            "app_name": request.app.state.settings.app_name,
            "listing": listing,
        },
    )


@router.get("/slack-lab")
def slack_lab(request: Request):
    repository = _repository(request)
    templates = _templates(request)
    return templates.TemplateResponse(
        request,
        "slack_lab.html",
        {
            "request": request,
            "app_name": request.app.state.settings.app_name,
            "guest_scenarios": repository.list_slack_lab_rows(),
        },
    )
