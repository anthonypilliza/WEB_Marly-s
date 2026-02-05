import os
import shutil
import json
import re
import datetime 
from fastapi import FastAPI, Request, Form, Depends, HTTPException, Response, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
import models
from database import get_db, engine
from fastapi import Query
from fpdf import FPDF
from typing import Optional 
# IMPORTACIÓN DE PDF
try:
    from fpdf import FPDF
except ImportError:
    print("Error: La librería fpdf2 no se detecta. Ejecuta 'pip install fpdf2'")

# 1. INICIALIZACIÓN
app = FastAPI()

# 2. CONFIGURACIÓN DE CARPETAS Y ESTÁTICOS
if not os.path.exists("static/uploads"):
    os.makedirs("static/uploads")
if not os.path.exists("informes"):
    os.makedirs("informes")


app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Crear tablas
models.Base.metadata.create_all(bind=engine)

# --- UTILIDADES ---
def es_password_segura(password: str) -> bool:
    if len(password) < 6: return False
    if not re.search(r"[A-Z]", password): return False
    if not re.search(r"[a-z]", password): return False
    if not re.search(r"[0-9]", password): return False
    return True

# --- RUTAS DE REGISTRO Y LOGIN ---

@app.get("/registro", response_class=HTMLResponse)
async def registro_page(request: Request):
    return templates.TemplateResponse("registro.html", {"request": request})

@app.post("/registro")
async def registrar_usuario(
    request: Request, 
    nombre_u: str = Form(...), 
    nombre_c: str = Form(...), 
    email: str = Form(...),
    telefono: str = Form(...),
    psw: str = Form(...),
    rol: str = Form(...),
    db: Session = Depends(get_db)
):
    if not es_password_segura(psw):
        return templates.TemplateResponse("registro.html", {"request": request, "error": "Contraseña inválida."})

    existe_user = db.query(models.Usuario).filter(models.Usuario.nombre_usuario == nombre_u).first()
    if existe_user:
        return templates.TemplateResponse("registro.html", {"request": request, "error": "El usuario ya existe."})

    try:
        nuevo_usuario = models.Usuario(
            nombre_usuario=nombre_u, nombre_completo=nombre_c,
            email=email, telefono=telefono, password=psw, rol=rol
        )
        db.add(nuevo_usuario)
        db.commit()
        return RedirectResponse(url="/?msg=Usuario+registrado+exitosamente", status_code=303)
    except Exception as e:
        db.rollback()
        return templates.TemplateResponse("registro.html", {"request": request, "error": "Error al guardar."})

@app.get("/", response_class=HTMLResponse)
async def login_page(request: Request, msg: str = None):
    return templates.TemplateResponse("login.html", {"request": request, "msg": msg})

@app.post("/login")
async def login(nombre: str = Form(...), psw: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(models.Usuario).filter(models.Usuario.nombre_usuario == nombre).first()
    
    if user and user.password == psw:
        if user.rol == "Administrador":
            res = RedirectResponse(url="/dashboard/admin", status_code=303)
        else:
            res = RedirectResponse(url="/dashboard/empleado", status_code=303)
        
        res.set_cookie(key="user_rol", value=user.rol)
        res.set_cookie(key="user_name", value=user.nombre_completo)
        return res
    
    return RedirectResponse(url="/?msg=Error:+Credenciales+incorrectas", status_code=303)

@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/registro", status_code=303)
    response.delete_cookie("user_rol")
    response.delete_cookie("user_name")
    return response

# --- DASHBOARDS SEPARADOS ---

@app.get("/dashboard/empleado", response_class=HTMLResponse)
async def dashboard_empleado(request: Request, db: Session = Depends(get_db)):
    rol = request.cookies.get("user_rol")
    if not rol or rol != "Empleado":
        return RedirectResponse(url="/?msg=Acceso+denegado", status_code=303)
    
    nombre = request.cookies.get("user_name")
    productos = db.query(models.Producto).all()
    return templates.TemplateResponse("dashboard_empleado.html", {
        "request": request, "nombre": nombre, "rol": rol, "productos": productos
    })

@app.get("/dashboard/admin", response_class=HTMLResponse)
async def dashboard_admin(request: Request, db: Session = Depends(get_db)):
    rol = request.cookies.get("user_rol")
    if not rol or rol != "Administrador":
        return RedirectResponse(url="/?msg=Acceso+denegado", status_code=303)
    
    nombre = request.cookies.get("user_name")
    productos = db.query(models.Producto).all()
    
    # --- CORRECCIÓN DEL ERROR 'desc' ---
    top_ventas = db.query(
        models.DetalleVenta.producto_nombre,
        func.sum(models.DetalleVenta.cantidad).label("total_cantidad")
    ).group_by(models.DetalleVenta.producto_nombre).order_by(desc("total_cantidad")).limit(5).all()

    total_recaudado = db.query(func.sum(models.Venta.total)).scalar() or 0
    num_ventas = db.query(func.count(models.Venta.id)).scalar() or 0

    return templates.TemplateResponse("dashboard_admin.html", {
        "request": request, "nombre": nombre, "rol": rol,
        "productos": productos, "top_ventas": top_ventas,
        "total_recaudado": total_recaudado, "num_ventas": num_ventas
    })

# --- GESTIÓN DE PRODUCTOS (SOLO ADMIN) ---

@app.post("/menu/agregar")
async def agregar_menu(
    nombre: str = Form(...),
    precio: float = Form(...),
    imagen_archivo: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if precio <= 0:
        return RedirectResponse(url="/dashboard/admin?msg=Error:+El+precio+debe+ser+mayor+a+0", status_code=303)
    nombre_seguro = re.sub(r'[^a-zA-Z0-9]', '_', nombre.lower())
    extension = imagen_archivo.filename.split(".")[-1]
    nombre_final_archivo = f"{nombre_seguro}.{extension}"
    ruta_final = os.path.join("static/uploads", nombre_final_archivo)

    with open(ruta_final, "wb") as buffer:
        shutil.copyfileobj(imagen_archivo.file, buffer)

    link_para_web = f"/static/uploads/{nombre_final_archivo}"
    nuevo_plato = models.Producto(nombre=nombre, precio=precio, imagen=link_para_web)
    db.add(nuevo_plato)
    db.commit()
    
    return RedirectResponse(url="/dashboard/admin?msg=Plato+Cargado", status_code=303)

@app.get("/menu/eliminar/{id}")
async def eliminar_plato(id: int, db: Session = Depends(get_db)):
    plato = db.query(models.Producto).filter(models.Producto.id == id).first()
    if plato:
        db.delete(plato)
        db.commit()
    return RedirectResponse(url="/dashboard/admin?msg=Plato+eliminado", status_code=303)

# --- PROCESO DE VENTA (EMPLEADO) ---

@app.post("/venta/finalizar")
async def finalizar_venta(
    ruc: str = Form(...),
    nombre_c: str = Form(...),
    direccion: str = Form(...),
    telefono: str = Form(...),
    total: float = Form(...),
    metodo_pago: str = Form(...),
    carrito_data: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # 1. Crear Venta
        nueva_venta = models.Venta(
            ruc_cliente=ruc, nombre_cliente=nombre_c,
            direccion_cliente=direccion, telefono_cliente=telefono,
            total=total, metodo_pago=metodo_pago
        )
        db.add(nueva_venta)
        db.commit()
        db.refresh(nueva_venta)

        # 2. Guardar detalles para reportes
        items = json.loads(carrito_data)
        for item in items:
            detalle = models.DetalleVenta(
                venta_id=nueva_venta.id,
                producto_nombre=item['nombre'],
                cantidad=item['cantidad'],
                precio_unitario=item['precio']
            )
            db.add(detalle)
        
        db.commit()
        return RedirectResponse(url=f"/factura/{nueva_venta.id}", status_code=303)
    except Exception as e:
        db.rollback()
        return RedirectResponse(url="/dashboard/empleado?msg=Error+en+facturación", status_code=303)

@app.get("/factura/{venta_id}", response_class=HTMLResponse)
async def ver_factura(request: Request, venta_id: int, db: Session = Depends(get_db)):
    venta = db.query(models.Venta).filter(models.Venta.id == venta_id).first()
    if not venta:
        return RedirectResponse(url="/dashboard/empleado?msg=Error:+Factura+no+encontrada", status_code=303)
    return templates.TemplateResponse("factura_detalle.html", {"request": request, "venta": venta})




# --- RUTA PARA ACTUALIZAR PLATO ---


@app.post("/menu/actualizar/{id}")
async def actualizar_plato(
    id: int, 
    nombre: str = Form(...), 
    precio: float = Form(...), 
    imagen_archivo: Optional[UploadFile] = File(None), # Ahora es opcional
    db: Session = Depends(get_db)
):
    if precio <= 0:
        return RedirectResponse(url="/dashboard/admin?msg=Error:+El+precio+debe+ser+mayor+a+0", status_code=303)
    plato = db.query(models.Producto).filter(models.Producto.id == id).first()
    if not plato:
        return RedirectResponse(url="/dashboard/admin?msg=Error+Plato+no+existe", status_code=303)

    # 1. Actualizar texto
    plato.nombre = nombre
    plato.precio = precio

    # 2. Actualizar imagen solo si se subió una nueva
    if imagen_archivo and imagen_archivo.filename:
        # Limpieza de nombre
        nombre_seguro = re.sub(r'[^a-zA-Z0-9]', '_', nombre.lower())
        extension = imagen_archivo.filename.split(".")[-1]
        nombre_final = f"update_{nombre_seguro}.{extension}"
        ruta_final = os.path.join("static/uploads", nombre_final)

        # Guardar archivo físico
        with open(ruta_final, "wb") as buffer:
            shutil.copyfileobj(imagen_archivo.file, buffer)
        
        # Actualizar link en DB
        plato.imagen = f"/static/uploads/{nombre_final}"

    db.commit()
    return RedirectResponse(url="/dashboard/admin?msg=Plato+actualizado+con+éxito", status_code=303)

# --- GENERACIÓN DE PDF PROFESIONAL ---
@app.get("/reporte/pdf")
async def generar_pdf(
    inicio: str = Query(None), 
    fin: str = Query(None), 
    db: Session = Depends(get_db)
):
    query = db.query(models.Venta)

    # 1. Aplicar filtro solo si hay fechas
    if inicio and fin:
        try:
            # Convertimos strings a objetos datetime
            # Inicio: 2026-02-05 00:00:00
            f_inicio = datetime.datetime.strptime(inicio, "%Y-%m-%d")
            
            # Fin: 2026-02-05 23:59:59 (Para incluir TODO el día final)
            f_fin = datetime.datetime.strptime(fin, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            
            query = query.filter(models.Venta.fecha >= f_inicio, models.Venta.fecha <= f_fin)
        except ValueError:
            # Si el formato falla, no filtramos para no romper el PDF
            pass

    ventas = query.all()

    # 2. Generar el PDF
    pdf = FPDF()
    pdf.add_page()
    
    # --- Estética del Reporte ---
    pdf.set_font("Arial", "B", 16)
    pdf.set_text_color(192, 57, 43)
    
    titulo = "REPORTE DE VENTAS"
    if inicio and fin:
        titulo += f"\n({inicio} a {fin})"
    
    pdf.multi_cell(190, 10, titulo, align="C")
    pdf.ln(5)

    # Si no hay ventas, mostramos un mensaje en el PDF en lugar de dejarlo vacío
    if not ventas:
        pdf.set_font("Arial", "I", 12)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(190, 20, "No se encontraron registros en este rango de fechas.", ln=True, align="C")
    else:
        # --- Dibujar Tabla (Tu código anterior de celdas) ---
        pdf.set_fill_color(230, 230, 230)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Arial", "B", 10)
        pdf.cell(20, 10, "ID", 1, 0, "C", True)
        pdf.cell(65, 10, "Cliente", 1, 0, "C", True)
        pdf.cell(40, 10, "Metodo", 1, 0, "C", True)
        pdf.cell(30, 10, "Fecha", 1, 0, "C", True)
        pdf.cell(35, 10, "Total", 1, 1, "C", True)

        pdf.set_font("Arial", "", 9)
        total_periodo = 0
        for v in ventas:
            pdf.cell(20, 8, str(v.id), 1, 0, "C")
            pdf.cell(65, 8, v.nombre_cliente[:30], 1, 0, "L")
            pdf.cell(40, 8, v.metodo_pago, 1, 0, "C")
            pdf.cell(30, 8, v.fecha.strftime('%Y-%m-%d'), 1, 0, "C")
            pdf.cell(35, 8, f"$ {v.total:.2f}", 1, 1, "R")
            total_periodo += v.total

        pdf.ln(5)
        pdf.set_font("Arial", "B", 12)
        pdf.cell(155, 10, "TOTAL RECAUDADO:", 0, 0, "R")
        pdf.cell(35, 10, f"$ {total_periodo:.2f}", 0, 1, "R")

    # 3. Respuesta de descarga
    pdf_path = "informes/reporte_marlys.pdf"
    pdf.output(pdf_path)
    return Response(content=open(pdf_path, "rb").read(), media_type="application/pdf")
@app.get("/dashboard")
async def redireccion_inteligente(request: Request):
    rol = request.cookies.get("user_rol")
    
    # Si no hay rol, al login
    if not rol:
        return RedirectResponse(url="/?msg=Inicia+sesión", status_code=303)
    
    # Si es Admin, a su panel
    if rol == "Administrador":
        return RedirectResponse(url="/dashboard/admin", status_code=303)
    
    # Por defecto, al de empleado
    return RedirectResponse(url="/dashboard/empleado", status_code=303)