from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# लोकल टेस्टिंगसाठी SQLite (PostgreSQL साठी: "postgresql://user:password@localhost/finance_db")
DATABASE_URL = "sqlite:///./finance.db"

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# प्रत्येक API रिक्वेस्टसाठी डेटाबेस सेशन देणारे फंक्शन
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()