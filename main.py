# ─────────────────────────────────────────────────────────────────────────────
# Imports
# ─────────────────────────────────────────────────────────────────────────────
from fastapi import FastAPI, Depends, HTTPException, Header, UploadFile, File, Form
from sqlalchemy.orm import Session# from database import SessionLocal, engine
import os #file handling and directory management
import shutil # for file operations like copying and moving files from one location to another
import zipfile # for handling zip files 
from datetime import datetime # for timestamping files and folders
from database import SessionLocal, engine
import models # for database models and ORM mapping
from schemas import UserCreate, LoginSchema, FarmerCreate, FarmerRead
from auth import hash_password, verify_password, get_current_user
from peak_service import PeakDetectionService, PEAK_OUTPUT_DIR
from ssm_csv import SSMService

# ─────────────────────────────────────────────────────────────────────────────
# App setup
# ─────────────────────────────────────────────────────────────────────────────
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="MIT_soil_nutrients API")

service = SSMService()
peak_service = PeakDetectionService()

BASE_DIR = "temp_data"
OUTPUT_DIR = "outputs"

os.makedirs(BASE_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(PEAK_OUTPUT_DIR, exist_ok=True)


# ─────────────────────────────────────────────────────────────────────────────
# DB Dependency
# ─────────────────────────────────────────────────────────────────────────────
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def admin_only(email: str = Header(...), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == email).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Inactive user")

    role = db.query(models.Role).filter(models.Role.id == user.role_id).first()

    if not role or role.name != "admin":
        raise HTTPException(status_code=403, detail="Access denied. Admin only.")

    return user


# ─────────────────────────────────────────────────────────────────────────────
# USER MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/register")
def register(user: UserCreate, db: Session = Depends(get_db)):

    if db.query(models.User).filter(models.User.email == user.email).first():
        raise HTTPException(status_code=400, detail="Email already exists")

    if db.query(models.User).filter(models.User.username == user.username).first():
        raise HTTPException(status_code=400, detail="Username already exists")

    if db.query(models.User).filter(models.User.phone == user.phone).first():
        raise HTTPException(status_code=400, detail="Phone already exists")

    role = db.query(models.Role).filter(models.Role.id == user.role_id).first()
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role")

    new_user = models.User(
        username=user.username.lower(),
        email=user.email,
        phone=user.phone,
        password=hash_password(user.password),
        first_name=user.first_name,
        last_name=user.last_name,
        father_name=user.father_name,
        mother_name=user.mother_name,
        role_id=user.role_id
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "user_id": new_user.id,
        "email": new_user.email,
        "role": role.name
    }


@app.post("/login")
def login(data: LoginSchema, db: Session = Depends(get_db)):

    user = db.query(models.User).filter(
        models.User.username == data.username
    ).first()

    if not user or not verify_password(data.password, user.password):
        raise HTTPException(status_code=400, detail="Invalid credentials")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="User is inactive")

    role = db.query(models.Role).filter(models.Role.id == user.role_id).first()

    return {
        "message": "Login successful",
        "user_id": user.id,
        "email": user.email,
        "role": role.name,
        "note": "Use your email in header for authentication"
    }


@app.get("/users")
def get_users(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_only)
):
    users = db.query(models.User).filter(models.User.is_active == True).all()

    return [
        {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "phone": user.phone,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "father_name": user.father_name,
            "mother_name": user.mother_name,
            "role_id": user.role_id,
            "is_active": user.is_active,
        }
        for user in users
    ]


@app.get("/roles")
def get_roles(db: Session = Depends(get_db)):
    return db.query(models.Role).all()


@app.delete("/delete-user/{username}")
def delete_user(
    username: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_only),
):
    user = db.query(models.User).filter(
        models.User.username == username
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_active = False
    db.commit()

    return {"message": "User deactivated successfully"}


# ─────────────────────────────────────────────────────────────────────────────
# FARMER MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/farmers", response_model=FarmerRead)
def create_farmer(farmer: FarmerCreate, db: Session = Depends(get_db)):
    # Check if aadhar_number already exists
    if db.query(models.Farmer).filter(models.Farmer.aadhar_number == farmer.aadhar_number).first():
        raise HTTPException(status_code=400, detail="Aadhar number already exists")

    # Check if mobile_number already exists
    if db.query(models.Farmer).filter(models.Farmer.mobile_number == farmer.mobile_number).first():
        raise HTTPException(status_code=400, detail="Mobile number already exists")

    new_farmer = models.Farmer(
        farmer_name=farmer.farmer_name,
        address=farmer.address,
        mobile_number=farmer.mobile_number,
        aadhar_number=farmer.aadhar_number,
        survey_number=farmer.survey_number,
        land_area_acres=farmer.land_area_acres,
        soil_type=farmer.soil_type,
        main_crop_type=farmer.main_crop_type,
        irrigation_source=farmer.irrigation_source
    )

    db.add(new_farmer)
    db.commit()
    db.refresh(new_farmer)

    return new_farmer


@app.get("/farmers", response_model=list[FarmerRead])
def get_farmers(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_only)
):
    farmers = db.query(models.Farmer).all()
    return farmers


# ─────────────────────────────────────────────────────────────────────────────
# SSM PROCESSING API
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/process-file")
async def process_file(
    farmer_id: int = Form(...),  # ← Now as Form field
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db)
    ):
    # Validate farmer exists
    farmer = db.query(models.Farmer).filter(models.Farmer.farmer_id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_stem = f"farmer_{farmer_id}_{timestamp}"

        job_folder = os.path.join(BASE_DIR, output_stem)
        os.makedirs(job_folder, exist_ok=True)

        saved_files = []
        ALLOWED_EXT = ('.ssm', '.txt', '.dat', '.csv', '.zip')

        for file in files:

            if not file.filename.lower().endswith(ALLOWED_EXT):
                continue

            unique_name = f"{datetime.now().timestamp()}_{file.filename}"
            file_path = os.path.join(job_folder, unique_name)

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            file.file.close()
            saved_files.append(unique_name)

            # Extract zip files
            if file.filename.lower().endswith(".zip"):
                extract_folder = os.path.join(job_folder, f"{unique_name}_extracted")
                os.makedirs(extract_folder, exist_ok=True)

                with zipfile.ZipFile(file_path, "r") as zip_ref:
                    zip_ref.extractall(extract_folder)

        # Process all files
        service.process_folder(job_folder)

        # Export CSV
        converted_csv_path = os.path.join(OUTPUT_DIR, f"{output_stem}.csv")
        service.export_csv(converted_csv_path)

        # Peak detection
        peak_service.load_csv(converted_csv_path)
        peaks = peak_service.detect_peaks(top_n=27)

        peak_output_path = peak_service.export_peaks_csv(output_stem, top_n=27)
        peak_json_path = peak_service.export_peaks_json(output_stem, top_n=27)

        total_peaks = sum(len(items) for items in peaks.values())

        return {
            "status": "success",
            "farmer_id": farmer_id,
            "farmer_name": farmer.farmer_name,
            "files_received": saved_files,
            "converted_csv_path": os.path.abspath(converted_csv_path),
            "peak_output_path": peak_output_path,
            "peak_json_path": peak_json_path,
            "datasets_processed": len(peaks),
            "total_peaks_found": total_peaks,
        }

    except Exception as e:
        print("ERROR:", str(e))
        raise HTTPException(status_code=500, detail=str(e))
    abcdefg