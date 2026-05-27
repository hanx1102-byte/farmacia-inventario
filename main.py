
from sqlmodel import Field, Session, SQLModel, create_engine, select, func
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
from typing import Optional
 
class Medicamento(SQLModel, table=True):
    codigo:        int   = Field(primary_key=True)
    nombre:        str
    presentacion:  str  
    cantidad:      int   
    valor_unitario: float
    concentracion:     str   = Field(default="")  
    numero_lote:       str   = Field(default="")   
    fecha_vencimiento: str   = Field(default="") 
 
class MedicamentoUpdate(SQLModel):
    nombre:        Optional[str]   = None
    presentacion:  Optional[str]   = None
    cantidad:      Optional[int]   = None
    valor_unitario: Optional[float] = None
    concentracion:     Optional[str]   = None  
    numero_lote:       Optional[str]   = None  
    fecha_vencimiento: Optional[str]   = None  
    
postgres_url = "postgresql://postgres:postgres123@localhost/farmacia"
engine = create_engine(postgres_url, echo=True)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)
 
 
@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")
 

def validar_medicamento(nombre, presentacion, cantidad, valor_unitario):
    
    if not nombre or not nombre.strip():
        return "El nombre no puede estar vacío"
    if not presentacion or not presentacion.strip():
        return "La presentación no puede estar vacía"
    if cantidad < 0:
        return "La cantidad no puede ser negativa"
    if valor_unitario < 0:
        return "El valor unitario no puede ser negativo"
    return None  # Sin errores
 
@app.get("/", response_class=HTMLResponse)
async def mostrar_inventario(request: Request):
    with Session(engine) as session:
        medicamentos = session.exec(
            select(Medicamento).order_by(Medicamento.codigo.asc())
        ).all()
        return templates.TemplateResponse(
            request=request,
            name="medicamentos.html",
            context={"medicamentos": medicamentos}
        )

@app.get("/medicamento/detalle/{codigo}", response_class=HTMLResponse)
async def detalle_medicamento(request: Request, codigo: int):
    with Session(engine) as session:
        medicamento = session.get(Medicamento, codigo)
        if not medicamento:
            raise HTTPException(status_code=404, detail="Medicamento no encontrado")
        return templates.TemplateResponse(
            request=request,
            name="medicamento_detalle.html",
            context={"medicamento": medicamento}
        )
 
@app.get("/presentacion/{presentacion}", response_class=HTMLResponse)
async def medicamentos_por_presentacion(request: Request, presentacion: str):
    with Session(engine) as session:
        medicamentos = session.exec(
            select(Medicamento).where(
                Medicamento.presentacion == presentacion
            ).order_by(Medicamento.codigo.asc())
        ).all()
        if not medicamentos:
            raise HTTPException(
                status_code=404,
                detail=f"No hay medicamentos con presentación '{presentacion}'"
            )
        return templates.TemplateResponse(
            request=request,
            name="medicamento_presentacion.html",
            context={"medicamentos": medicamentos, "presentacion": presentacion}
        )
 
@app.get("/buscar/{nombre}", response_class=HTMLResponse)
async def buscar_por_nombre(request: Request, nombre: str):
    with Session(engine) as session:
        medicamentos = session.exec(
            select(Medicamento).where(
                Medicamento.nombre.ilike(f"%{nombre}%")
            )
        ).all()
        return templates.TemplateResponse(
            request=request,
            name="medicamentos.html",
            context={
                "medicamentos": medicamentos,
                "busqueda": nombre
            }
        )
 
@app.post("/medicamento")
def registrar_medicamento(nuevo: Medicamento):
    # Validar datos antes de guardar
    error = validar_medicamento(
        nuevo.nombre, nuevo.presentacion,
        nuevo.cantidad, nuevo.valor_unitario
    )
    if error:
        raise HTTPException(status_code=400, detail=error)
 
    with Session(engine) as session:
        # Verificar que el código no exista
        if session.get(Medicamento, nuevo.codigo):
            raise HTTPException(
                status_code=400,
                detail=f"Ya existe un medicamento con código {nuevo.codigo}"
            )
        session.add(nuevo)
        session.commit()
        session.refresh(nuevo)
        return {
            "mensaje": "Medicamento registrado exitosamente",
            "medicamento": nuevo
        }
 
 

@app.put("/medicamento/{codigo}")
def modificar_medicamento(codigo: int, datos: MedicamentoUpdate):
    with Session(engine) as session:
        med = session.get(Medicamento, codigo)
        if not med:
            raise HTTPException(status_code=404, detail="Medicamento no encontrado")
 
        # Actualizar solo los campos que llegaron
        if datos.nombre is not None:
            if not datos.nombre.strip():
                raise HTTPException(status_code=400, detail="El nombre no puede estar vacío")
            med.nombre = datos.nombre
 
        if datos.presentacion is not None:
            if not datos.presentacion.strip():
                raise HTTPException(status_code=400, detail="La presentación no puede estar vacía")
            med.presentacion = datos.presentacion
 
        if datos.cantidad is not None:
            if datos.cantidad < 0:
                raise HTTPException(status_code=400, detail="La cantidad no puede ser negativa")
            med.cantidad = datos.cantidad
 
        if datos.valor_unitario is not None:
            if datos.valor_unitario < 0:
                raise HTTPException(status_code=400, detail="El valor no puede ser negativo")
            med.valor_unitario = datos.valor_unitario
 
        session.add(med)
        session.commit()
        session.refresh(med)
        return {
            "mensaje": "Medicamento actualizado exitosamente",
            "medicamento": med
        }
 
 

@app.delete("/medicamento/{codigo}")
def eliminar_medicamento(codigo: int):
    with Session(engine) as session:
        med = session.get(Medicamento, codigo)
        if not med:
            raise HTTPException(status_code=404, detail="Medicamento no encontrado")
        nombre = med.nombre
        session.delete(med)
        session.commit()
        return {"mensaje": f"Medicamento '{nombre}' eliminado exitosamente"}
 
 

@app.get("/inventario/valor-total")
def valor_total_inventario():
    with Session(engine) as session:
        medicamentos = session.exec(select(Medicamento)).all()
        if not medicamentos:
            return {"mensaje": "Inventario vacío", "valor_total": 0}
 
        # Calcular valor total de cada medicamento y el total general
        detalle = [
            {
                "codigo": m.codigo,
                "nombre": m.nombre,
                "cantidad": m.cantidad,
                "valor_unitario": m.valor_unitario,
                "valor_total": m.cantidad * m.valor_unitario
            }
            for m in medicamentos
        ]
        total_general = sum(d["valor_total"] for d in detalle)
 
        return {
            "detalle": detalle,
            "total_general": total_general,
            "total_productos": len(medicamentos)
        }
 

@app.post("/cargar-datos-prueba")
def cargar_datos_prueba():
    datos_prueba = [
        Medicamento(codigo=1, nombre="Acetaminofén 500mg",  presentacion="Tabletas", cantidad=100, valor_unitario=350,  concentracion="500mg",  numero_lote="LOT-001", fecha_vencimiento="2026-12-31"),
        Medicamento(codigo=2, nombre="Ibuprofeno 400mg",    presentacion="Tabletas", cantidad=80,  valor_unitario=420,  concentracion="400mg",  numero_lote="LOT-002", fecha_vencimiento="2026-08-15"),
        Medicamento(codigo=3, nombre="Amoxicilina 250mg",   presentacion="Cápsulas", cantidad=50,  valor_unitario=1200, concentracion="250mg",  numero_lote="LOT-003", fecha_vencimiento="2025-11-30"),
        Medicamento(codigo=4, nombre="Jarabe para la tos",  presentacion="Jarabe",   cantidad=30,  valor_unitario=8500, concentracion="120ml",  numero_lote="LOT-004", fecha_vencimiento="2025-06-20"),
        Medicamento(codigo=5, nombre="Vitamina C 1000mg",   presentacion="Tabletas", cantidad=200, valor_unitario=280,  concentracion="1000mg", numero_lote="LOT-005", fecha_vencimiento="2027-03-10"),
        Medicamento(codigo=6, nombre="Diclofenaco 75mg",    presentacion="Ampollas", cantidad=40,  valor_unitario=3500, concentracion="75mg",   numero_lote="LOT-006", fecha_vencimiento="2026-05-18"),
        Medicamento(codigo=7, nombre="Loratadina 10mg",     presentacion="Tabletas", cantidad=90,  valor_unitario=650,  concentracion="10mg",   numero_lote="LOT-007", fecha_vencimiento="2026-09-22"),
        Medicamento(codigo=8, nombre="Omeprazol 20mg",      presentacion="Cápsulas", cantidad=60,  valor_unitario=980,  concentracion="20mg",   numero_lote="LOT-008", fecha_vencimiento="2025-12-05"),
    ]
    cargados = 0
    with Session(engine) as session:
        for med in datos_prueba:
            if not session.get(Medicamento, med.codigo):
                session.add(med)
                cargados += 1
        session.commit()

        return {"mensaje": f"{cargados} medicamentos cargados exitosamente"}

@app.get("/lista")
def listar_medicamentos():
    with Session(engine) as session:
        medicamentos = session.exec(
            select(Medicamento).order_by(Medicamento.codigo.asc())
        ).all()
        return {"medicamentos": medicamentos, "total": len(medicamentos)}
