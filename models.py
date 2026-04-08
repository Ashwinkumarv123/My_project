from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, Text
from database import Base

class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True)
    email = Column(String(100), unique=True)
    phone = Column(String(15), unique=True)
    password = Column(String(255))
    first_name = Column(String(50))
    last_name = Column(String(50))
    father_name = Column(String(50))
    mother_name = Column(String(50))
    role_id = Column(Integer, ForeignKey("roles.id"))
    is_active = Column(Boolean, default=True)


class Farmer(Base):
    __tablename__ = "farmers"

    farmer_id = Column(Integer, primary_key=True, index=True)
    farmer_name = Column(String(100))
    address = Column(Text)
    mobile_number = Column(String(15))
    aadhar_number = Column(String(12))
    survey_number = Column(String(50))
    land_area_acres = Column(Float)
    soil_type = Column(String(50))
    main_crop_type = Column(String(50))
    irrigation_source = Column(String(50))