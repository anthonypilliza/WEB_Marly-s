from database import engine, Base
import models

# Esto crea físicamente las tablas en el archivo marlys.db
print("Creando base de datos...")
Base.metadata.create_all(bind=engine)
print("¡Éxito! Ahora deberías ver un archivo llamado 'marlys.db' en tu carpeta.")