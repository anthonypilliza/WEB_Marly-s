import os
import requests
from sqlalchemy.orm import Session
from database import SessionLocal
import models

def migrar():
    db = SessionLocal()
    # 1. Crear la carpeta si no existe
    if not os.path.exists("static/uploads"):
        os.makedirs("static/uploads")

    productos = db.query(models.Producto).all()
    
    print("Iniciando migración de imágenes...")
    
    for p in productos:
        # Si la imagen empieza con http, es un link externo
        if p.imagen and p.imagen.startswith("http"):
            try:
                nombre_archivo = f"local_{p.nombre.replace(' ', '_')}.jpg"
                ruta_local = os.path.join("static/uploads", nombre_archivo)
                
                # Descargar la imagen
                response = requests.get(p.imagen, stream=True)
                if response.status_code == 200:
                    with open(ruta_local, 'wb') as f:
                        for chunk in response.iter_content(1024):
                            f.write(chunk)
                    
                    # Actualizar el link en la base de datos
                    p.imagen = f"/static/uploads/{nombre_archivo}"
                    print(f"✅ Migrado: {p.nombre}")
                else:
                    print(f"❌ Error al descargar {p.nombre}")
            except Exception as e:
                print(f"⚠️ Falló {p.nombre}: {e}")
    
    db.commit()
    db.close()
    print("--- Migración Finalizada ---")

if __name__ == "__main__":
    migrar()