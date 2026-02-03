from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from uuid import uuid4, UUID   # ← FIX: UUID imported

from .database import engine, SessionLocal
from .models import Base, User, Boutique


Base.metadata.create_all(bind=engine)

app = FastAPI(title="Fashion App Backend")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def health_check():
    return {"status": "backend is running"}


@app.post("/users")
def create_user(
    phone: str,
    role: str,
    db: Session = Depends(get_db)
):
    user = User(
        id=uuid4(),
        phone=phone,
        role=role
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    
@app.get("/users")
def get_users(db: Session = Depends(get_db)):
    users = db.query(User).all()
    return [
        {
            "id": str(user.id),
            "phone": user.phone,
            "role": user.role,
            "is_active": user.is_active,
            "created_at": user.created_at
        }
        for user in users
    ]


    return {
        "id": str(user.id),
        "phone": user.phone,
        "role": user.role
    }


@app.post("/boutiques")
def create_boutique(
    user_id: UUID,          # ← FIX: was str, now UUID
    name: str,
    location: str,
    whatsapp_number: str,
    db: Session = Depends(get_db)
):
    boutique = Boutique(
        id=uuid4(),
        user_id=user_id,     # ← FIX: keep UUID, no conversion
        name=name,
        location=location,
        whatsapp_number=whatsapp_number
    )
    db.add(boutique)
    db.commit()
    db.refresh(boutique)

    return {
        "id": str(boutique.id),
        "user_id": boutique.user_id,
        "name": boutique.name,
        "location": boutique.location,
        "whatsapp_number": boutique.whatsapp_number
    }
