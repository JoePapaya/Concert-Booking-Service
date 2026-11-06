from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse

from src.api.data.schema import (
    VenueCreateRequest, 
    VenueResponse, 
    EventCreateRequest, 
    EventResponse, 
    BookingCreateRequest, 
    BookingResponse
)
from src.domain.exceptions import DomainError, VenueNotFoundError
from src.domain.venue import Venue
from src.domain.event import Event
from src.domain.booking import Booking
from domain.repositories.venue_repository import VenueRepository
from src.infrastructure.list_venue_repository import ListVenueRepository
from src.infrastructure.list_event_repository import ListEventRepository
from src.infrastructure.list_booking_repository import ListBookingRepository

app = FastAPI()

# --- 4. DEPENDENCY INJECTION ---
_venue_repo_instance = ListVenueRepository()
_event_repo = ListEventRepository()
_booking_repo = ListBookingRepository()


def get_venue_repository() -> VenueRepository:
    return _venue_repo_instance


def get_event_repository():
    return _event_repo


def get_booking_repository():
    return _booking_repo


@app.exception_handler(VenueNotFoundError)
async def venue_not_found_handler(request: Request, exc: VenueNotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


# --- EVENT ENDPOINTS ---
@app.post(
    "/events/",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event(
    data: EventCreateRequest,
    event_repo=Depends(get_event_repository),
    venue_repo=Depends(get_venue_repository),
):
    # Tjek om venue eksisterer
    venue_repo.find_venue(data.venue_id)

    event_id = event_repo.next_id() if hasattr(event_repo, "next_id") else len(event_repo.events) + 1
    new_event = Event(
        id=event_id,
        title=data.title,
        description=data.description,
        venue_id=data.venue_id,
        start_time=data.start_time,
        ticket_price=data.ticket_price,
        capacity=data.capacity,
    )
    event_repo.save_event(new_event)
    return new_event


@app.get("/events/{event_id}", response_model=EventResponse)
def get_event(event_id: int, event_repo=Depends(get_event_repository)):
    return event_repo.find_event(event_id)


@app.put("/events/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    data: EventCreateRequest,
    event_repo=Depends(get_event_repository),
    venue_repo=Depends(get_venue_repository),
):
    venue_repo.find_venue(data.venue_id)

    event = event_repo.find_event(event_id)
    # Brug evt. en update-metode på entiteten for at sikre domæneregler, f.eks. event.update(...)
    event.title = data.title
    event.description = data.description
    event.venue_id = data.venue_id
    event.start_time = data.start_time
    event.ticket_price = data.ticket_price
    event.capacity = data.capacity
    
    # Sørg for at gemme ændringen i repoet, hvis det kræves af implementeringen
    if hasattr(event_repo, "save_event"):
        event_repo.save_event(event)
        
    return event


@app.delete("/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: int, event_repo=Depends(get_event_repository)
):
    event = event_repo.find_event(event_id)
    if hasattr(event_repo, "delete_event"):
        event_repo.delete_event(event_id)
    else:
        event_repo.events.remove(event)
    return None


# --- VENUE ENDPOINTS ---
@app.get("/venues/{venue_id}", response_model=VenueResponse)
def get_venue_by_id(
    venue_id: int, repo: VenueRepository = Depends(get_venue_repository)
):
    return repo.find_venue(venue_id)


@app.post(
    "/venues/",
    response_model=VenueResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_venue(
    venue_data: VenueCreateRequest,
    repo: VenueRepository = Depends(get_venue_repository),
):
    new_id = repo.next_id() if hasattr(repo, "next_id") else (len(repo.venue_liste) + 1 if hasattr(repo, "venue_liste") else 1)

    new_venue = Venue(
        id=new_id,
        name=venue_data.name,
        address=venue_data.address,
        capacity=venue_data.capacity,
    )

    repo.save_venue(new_venue)
    return new_venue


@app.put("/venues/{venue_id}", response_model=VenueResponse)
def update_venue(
    venue_id: int,
    venue_data: VenueCreateRequest,
    repo: VenueRepository = Depends(get_venue_repository),
):
    existing_venue = repo.find_venue(venue_id)

    # Opdater via domæne-logik/felter, så validering f.eks. tjekker tomt navn eller kapacitet
    existing_venue.name = venue_data.name
    existing_venue.address = venue_data.address
    existing_venue.capacity = venue_data.capacity

    return existing_venue


@app.delete("/venues/{venue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_venue(
    venue_id: int, repo: VenueRepository = Depends(get_venue_repository)
):
    venue = repo.find_venue(venue_id)
    if hasattr(repo, "delete_venue"):
        repo.delete_venue(venue_id)
    else:
        repo.venue_liste.remove(venue)
    return None


# --- BOOKING ENDPOINTS ---
# --- BOOKING ENDPOINTS ---

@app.post(
    "/bookings/",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_booking(
    data: BookingCreateRequest,
    booking_repo=Depends(get_booking_repository),
    event_repo=Depends(get_event_repository),
    venue_repo=Depends(get_venue_repository),
):
    # 1. Valider at event og venue eksisterer (kaster de nye 404-fejl via repot)
    event_repo.find_event(data.assigned_event)
    venue_repo.find_venue(data.assigned_venue)

    # 2. Generér ID og booking-nummer sikkert på serveren
    booking_id = booking_repo.next_id() if hasattr(booking_repo, "next_id") else len(booking_repo.bookings) + 1
    generated_booking_number = f"BK-{booking_id:04d}"

    # 3. Opret booking-objektet
    new_booking = Booking(
        id=booking_id,
        assigned_event=data.assigned_event,
        booking_number=generated_booking_number,
        assigned_user=data.assigned_user,
        assigned_venue=data.assigned_venue,
        booking_date=data.booking_date,
    )
    
    # 4. Gem i repository
    booking_repo.save_booking(new_booking)
    return new_booking


@app.get("/bookings/{booking_id}", response_model=BookingResponse)
def get_booking(booking_id: int, booking_repo=Depends(get_booking_repository)):
    """Henter en specifik booking ud fra id."""
    return booking_repo.find_booking(booking_id)


@app.put("/bookings/{booking_id}", response_model=BookingResponse)
def update_booking(
    booking_id: int,
    data: BookingCreateRequest,
    booking_repo=Depends(get_booking_repository),
    event_repo=Depends(get_event_repository),
    venue_repo=Depends(get_venue_repository),
):
    """Opdaterer en eksisterende booking."""
    # Valider relationer først
    event_repo.find_event(data.assigned_event)
    venue_repo.find_venue(data.assigned_venue)

    # Find den eksisterende booking
    booking = booking_repo.find_booking(booking_id)
    
    # Opdater felter (eller via en metode på entiteten)
    booking.assigned_event = data.assigned_event
    booking.assigned_user = data.assigned_user
    booking.assigned_venue = data.assigned_venue
    booking.booking_date = data.booking_date

    # Gem ændringen
    booking_repo.save_booking(booking)
    return booking


@app.delete("/bookings/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_booking(
    booking_id: int, booking_repo=Depends(get_booking_repository)
):
    """Sletter en booking ud fra id."""
    # Sørg for at den findes (kaster BookingNotFoundError hvis ikke)
    booking_repo.find_booking(booking_id)
    
    if hasattr(booking_repo, "delete_booking"):
        booking_repo.delete_booking(booking_id)
    else:
        # Fallback hvis repository bruger intern liste
        booking = booking_repo.find_booking(booking_id)
        booking_repo.bookings.remove(booking)
        
    return None