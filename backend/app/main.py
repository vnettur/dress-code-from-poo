from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from uuid import uuid4, UUID   # ← FIX: UUID imported
from datetime import datetime, timedelta
from .models import Stock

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

@app.post("/stocks")
def create_stock(
    boutique_id: UUID,
    image_url: str,
    price: int,
    size: str,
    db: Session = Depends(get_db)
):
    now = datetime.utcnow()
    stock = Stock(
        id=uuid4(),
        boutique_id=boutique_id,
        image_url=image_url,
        price=price,
        size=size,
        created_at=now,
        expires_at=now + timedelta(hours=24)
    )
    db.add(stock)
    db.commit()
    db.refresh(stock)

    return {
        "id": str(stock.id),
        "boutique_id": str(stock.boutique_id),
        "expires_at": stock.expires_at
    }

@app.get("/boutiques")
def get_boutiques(db: Session = Depends(get_db)):
    boutiques = db.query(Boutique).all()
    return [
        {
            "id": str(b.id),
            "user_id": str(b.user_id),
            "name": b.name,
            "location": b.location,
            "whatsapp_number": b.whatsapp_number,
            "is_verified": b.is_verified,
            "created_at": b.created_at
        }
        for b in boutiques
    ]

@app.get("/feed")
def get_feed(
    view: str = "card",          # card | grid
    cluster: str = "none",        # none | price
    limit: int = 1,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    now = datetime.utcnow()

    # Base query: fresh & active stock only
    base_query = (
        db.query(Stock)
        .filter(
            Stock.expires_at > now,
            Stock.is_active == True
        )
        .order_by(Stock.created_at.desc())
    )

    # -----------------------------------
    # CARD VIEW (SWIPE MODE)
    # -----------------------------------
    if view == "card":
        stocks = base_query.offset(offset).limit(limit).all()

        return {
            "view": "card",
            "offset": offset,
            "data": [
                {
                    "stock_id": str(s.id),
                    "image_url": s.image_url,
                    "price": s.price,
                    "size": s.size,
                    "boutique_id": str(s.boutique_id)
                }
                for s in stocks
            ]
        }

    # -----------------------------------
    # GRID VIEW (PINCH OUT)
    # -----------------------------------
    if view == "grid" and cluster == "price":
        stocks = base_query.offset(offset).limit(30).all()

        bands = {
            "UNDER_1000": {
                "label": "Under ₹1000",
                "min": 0,
                "max": 999,
                "items": []
            },
            "BETWEEN_1000_1999": {
                "label": "₹1000 – ₹1999",
                "min": 1000,
                "max": 1999,
                "items": []
            },
            "ABOVE_2000": {
                "label": "₹2000+",
                "min": 2000,
                "max": None,
                "items": []
            }
        }

        for s in stocks:
            item = {
                "stock_id": str(s.id),
                "image_url": s.image_url,
                "price": s.price,
                "boutique_id": str(s.boutique_id)
            }

            if s.price < 1000:
                bands["UNDER_1000"]["items"].append(item)
            elif 1000 <= s.price <= 1999:
                bands["BETWEEN_1000_1999"]["items"].append(item)
            else:
                bands["ABOVE_2000"]["items"].append(item)

        return {
            "view": "grid",
            "cluster": "price",
            "offset": offset,
            "bands": list(bands.values())
        }

    # -----------------------------------
    # FALLBACK (INVALID PARAMS)
    # -----------------------------------
    return {
        "error": "Invalid view or cluster type"
    }


