from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# 1. Definimos el nombre del archivo de base de datos
SQLALCHEMY_DATABASE_URL = "sqlite:///./marlys.db"

# 2. Creamos el motor de conexión
# 'check_same_thread': False es necesario solo para SQLite en FastAPI
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})

# 3. Creamos una fábrica de sesiones (para hacer consultas)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 4. Clase base para que nuestros modelos hereden de ella
Base = declarative_base()

# Función de ayuda para obtener la base de datos en las rutas
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()