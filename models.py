from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database import Base
import datetime

class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    nombre_usuario = Column(String, unique=True, index=True)
    nombre_completo = Column(String)
    email = Column(String, unique=True)
    telefono = Column(String)
    password = Column(String)
    rol = Column(String)

class Venta(Base):
    __tablename__ = "ventas"
    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(DateTime, default=datetime.datetime.now)
    ruc_cliente = Column(String)
    nombre_cliente = Column(String)
    direccion_cliente = Column(String)
    telefono_cliente = Column(String)
    total = Column(Float)
    metodo_pago = Column(String)
    
    # IMPORTANTE: Este nombre "detalles" es el que SQLAlchemy no encontraba
    detalles = relationship("DetalleVenta", back_populates="venta")

class DetalleVenta(Base):
    __tablename__ = "detalles_ventas"
    id = Column(Integer, primary_key=True, index=True)
    venta_id = Column(Integer, ForeignKey("ventas.id"))
    producto_nombre = Column(String)
    cantidad = Column(Integer)
    precio_unitario = Column(Float)
    
    # IMPORTANTE: Aquí "back_populates" debe decir "detalles" 
    # porque así se llama la variable en la clase Venta
    venta = relationship("Venta", back_populates="detalles")

class Producto(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String)
    precio = Column(Float)
    imagen = Column(String)