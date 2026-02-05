from database import SessionLocal
import models

db = SessionLocal()

platos = [
    {
        "nombre": "Picaña al Carbón (400g)",
        "precio": 18.50,
        "imagen": "https://images.unsplash.com/photo-1594041680534-e8c8cdebd659?q=80&w=500"
    },
    {
        "nombre": "Lomo Fino de Res",
        "precio": 15.00,
        "imagen": "https://images.unsplash.com/photo-1546241072-48010ad28c2c?q=80&w=500"
    },
    {
        "nombre": "Chorizo Argentino (2 unid)",
        "precio": 6.50,
        "imagen": "https://images.unsplash.com/photo-1588123190131-1c3fac394f4b?q=80&w=500"
    },
    {
        "nombre": "Costillas BBQ Marly's",
        "precio": 14.25,
        "imagen": "https://images.unsplash.com/photo-1544025162-d76694265947?q=80&w=500"
    },
    {
        "nombre": "Parrillada Familiar (4 pers)",
        "precio": 45.00,
        "imagen": "https://images.unsplash.com/photo-1555939594-58d7cb561ad1?q=80&w=500"
    }
]

for p in platos:
    # Solo agregamos si no existe
    if not db.query(models.Producto).filter(models.Producto.nombre == p["nombre"]).first():
        nuevo = models.Producto(nombre=p["nombre"], precio=p["precio"], imagen=p["imagen"])
        db.add(nuevo)

db.commit()
print("🔥 Menú de Marly's 90 cargado con éxito.")
db.close()