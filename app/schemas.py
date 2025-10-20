from typing import List, Optional
from pydantic import BaseModel  # pylint: disable=no-name-in-module
from humps import camelize
from datetime import datetime, timedelta
from pydantic import validator


class CamelModel(BaseModel):
    class Config:
        alias_generator = camelize
        allow_population_by_field_name = True
        orm_mode = True
        anystr_strip_whitespace = True


class PydanticError(BaseModel):
    loc: List[str]
    msg: str
    type: str
    codes: Optional[str]
    didYouMean: Optional[str]

    def errors(self):
        return [self.dict(by_alias=True)]


class BookAppointment(CamelModel):
    id: str
    ref_id: Optional[str]
    first_name: Optional[str]
    last_name: Optional[str]
    cell_phone_number: Optional[str]
    email: Optional[str]

# Validation schema for api/v1/referrals (POST)
class CreateReferral(CamelModel):
    partner_name: str
    patient_email: str
    referral_code: Optional[str]  # Will be generated if not provided
    valid_from: datetime = datetime.utcnow()
    valid_to: Optional[datetime] = None # Defaults to 30 days from valid_from if not provided
    notes: Optional[str]

    # Validator to check and set valid_to if it's missing
    # pre=True means the validator runs before any other type conversion or validation
    # always=True ensures the validator runs everytime
    @validator("valid_to", pre=True, always=True)
    def set_valid_to(cls, v, values):
        # 'v' is the value passed in the request for valid_to
        # 'values' contains all other validated fields
        if v is None:
            if "valid_from" in values and isinstance(values["valid_from"], datetime):
                return values["valid_from"] + timedelta(days=30)
            else:
                return datetime.utcnow() + timedelta(days=30)
        return v

# Validation schema for api/v1/appointments (POST)
class CreateAppointment(CamelModel):
    referral_code: str
    start_at: datetime
    end_at: Optional[datetime] = None
    created_by: str

    # Validator logic to set end_at = start_at + 30 minutes if not provided.
    @validator("end_at", pre=True, always=True)
    def set_end_at_default(cls, v, values):
        if v is None and "start_at" in values:
            return values["start_at"] + timedelta(minutes=30)
        return v
    
    # Validator to ensure end_at is after start_at
    @validator("end_at")
    def end_at_must_be_after_start_at(cls, v, values):
        if v and values.get("start_at") and v <= values["start_at"]:
            raise ValueError("end_at must be strictly after start_at.")
        return v

from enum import Enum
class ReferralStatus(Enum):
    ACTIVE = "active"
    REVOKED = "revoked"
    EXPIRED = "expired"
    
class AppointmentStatus(Enum):
    SCHEDULED = "scheduled"
    CANCELLED = "cancelled"
    COMPLETED = "completed"

class Entity(Enum):
    PATIENT = "patient"
    PARTNER = "partner"
    STAFF = "staff"
       