from pydantic import BaseModel, EmailStr, validator
import re

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    phone: str
    password: str
    first_name: str
    last_name: str
    father_name: str
    mother_name: str
    role_id: int

    @validator("phone")
    def validate_phone(cls, v):
        if not re.fullmatch(r"\d{10}", v):
            raise ValueError("Phone must be exactly 10 digits")
        return v

    # ✅ FIX PASSWORD LENGTH
    @validator("password")
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")

        return v


class LoginSchema(BaseModel):
    username: str
    password: str


class FarmerCreate(BaseModel):
    farmer_name: str
    address: str
    mobile_number: str
    aadhar_number: str
    survey_number: str
    land_area_acres: float
    soil_type: str
    main_crop_type: str
    irrigation_source: str

    @validator("mobile_number")
    def validate_mobile_number(cls, v):
        if not re.fullmatch(r"\d{10}", v):
            raise ValueError("Mobile number must be exactly 10 digits")
        return v

    @validator("aadhar_number")
    def validate_aadhar_number(cls, v):
        if not re.fullmatch(r"\d{12}", v):
            raise ValueError("Aadhar number must be exactly 12 digits")
        return v


class FarmerRead(FarmerCreate):
    farmer_id: int