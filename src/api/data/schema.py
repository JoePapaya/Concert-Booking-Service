from pydantic import BaseModel, Field
from datetime import datetime


class VenueCreateRequest(BaseModel):
    

    name: str = Field(..., examples=["Royal Arena"])
    address: str = Field(..., examples=["Martin Luther Kings Vej 15"])
    capacity: int = Field(..., examples=[15000])


class VenueResponse(BaseModel):
   

    id: int
    name: str
    address: str
    capacity: int
    booked_count: int

    model_config = {"from_attributes": True}

class EventCreateRequest(BaseModel):
  title: str = Field(..., examples=["Rockkoncert 2026"])
  description: str = Field(..., examples=["Årets store sommerkoncert"])
  venue_id: int = Field(..., examples=[1])
  start_time: datetime = Field(..., examples=["2026-08-15T20:00:00"])
  ticket_price: float = Field(..., examples=[299.95])
  capacity: int = Field(..., examples=[5000])


class EventResponse(BaseModel):
  id: int
  title: str
  description: str
  venue_id: int
  start_time: datetime
  ticket_price: float 
  available_tickets: int

  model_config = {"from_attributes": True}


# --- Booking Schemas ---
class BookingCreateRequest(BaseModel):
  assigned_event: int = Field(..., examples=[1])
  booking_number: int = Field(..., examples=[1001])
  assigned_user: int = Field(..., examples=[42])
  assigned_venue: int = Field(..., examples=[1])
  booking_date: datetime = Field(..., examples=["2026-07-01T12:00:00"])


class BookingResponse(BaseModel):
  id: int
  assigned_event: int
  booking_number: int
  assigned_user: int
  assigned_venue: int
  booking_date: datetime

  model_config = {"from_attributes": True}