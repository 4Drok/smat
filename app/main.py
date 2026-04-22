from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
import app.models as models
from app.database import engine, get_db
from fastapi.middleware.cors import CORSMiddleware
from . import crud
from app import models,schemas,database




app = FastAPI(title="SMAT Backend Profesional")
# Configuración de orígenes permitidos
origins = ["*"] # En producción, especificar dominios reales
app.add_middleware(
    
	CORSMiddleware,
	allow_origins=origins,
    
	allow_credentials=True,
    
	allow_methods=["*"],
    
	allow_headers=["*"],
)

# Creación de tablas
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SMAT - Sistema de Monitoreo de Alerta Temprana",
    description="""
    API robusta para la gestión y monitoreo de desastres naturales.
    Permite la telemetría de sensores en tiempo real y el cálculo de niveles de riesgo.
    
    **Entidades principales:**
    * **Estaciones:** Puntos de monitoreo físico.
    * **Lecturas:** Datos capturados por sensores.
    * **Riesgos:** Análisis de criticidad basado en umbrales.
    """,
    version="1.0.0",
    terms_of_service="http://unmsm.edu.pe/terms/",
    contact={
        "name": "Soporte Técnico SMAT - FISI",
        "url": "http://fisi.unmsm.edu.pe",
        "email": "desarrollo.smat@unmsm.edu.pe",
    },
    license_info={
        "name": "Apache 2.0",
        "url": "https://www.apache.org/licenses/LICENSE-2.0.html",
    },
) 

#                                                                       --- ESQUEMAS ---
class EstacionCreate(BaseModel):
    id: int
    nombre: str
    ubicacion: str

class LecturaCreate(BaseModel):
    estacion_id: int
    valor: float

#                                                          --- ENDPOINTS EXISTENTES (ACTUALIZADOS) ---

@app.get(
    "/estaciones/stats", 
    tags=["Auditoria"], # Tag requerido 
    summary="Resumen ejecutivo del sistema", # Summary técnico 
    description="Dashboard que consolida el total de infraestructura y detecta alertas máximas mediante funciones agregadas SQL." 
)
def stats_ejecutivo(db: Session = Depends(get_db)):
    return crud.obtener_reporte_stats(db)


# Endpoint  Creación de Estaciones
@app.post("/estaciones/", status_code=201, tags=["Gestión de Infraestructura"], 
          summary="Registrar una nueva estación", 
          description="Inserta una estación física en la base de datos relacional.") 
def crear_estacion(estacion: EstacionCreate, db: Session = Depends(get_db)):
    nueva_estacion = models.EstacionDB(id=estacion.id, nombre=estacion.nombre, ubicacion=estacion.ubicacion)
    db.add(nueva_estacion)
    db.commit()
    db.refresh(nueva_estacion)
    return {"msj": "Estación guardada", "data": nueva_estacion}


#Endpoint  Registro de Lecturas (IoT)
@app.post("/lecturas/", status_code=201, tags=["Telemetría de Sensores"], 
          summary="Recibir datos de telemetría", 
          description="Recibe el valor de un sensor y lo vincula a una estación.") 
def registrar_lectura(lectura: LecturaCreate, db: Session = Depends(get_db)):
    #Logica implementada
    estacion = db.query(models.EstacionDB).filter(models.EstacionDB.id == lectura.estacion_id).first()
    if not estacion:
        raise HTTPException(status_code=404, detail="Estación no existe")
    nueva_lectura = models.LecturaDB(valor=lectura.valor, estacion_id=lectura.estacion_id)
    db.add(nueva_lectura)
    db.commit()
    return {"status": "Lectura guardada"}
#Endpoint  Cálculo de Riesgo

@app.get("/estaciones/{id}/riesgo", tags=["Análisis de Riesgo"], 
          summary="Evaluar nivel de peligro actual", 
          description="Analiza la última lectura recibida de una estación y determina si el estado es NORMAL, ALERTA o PELIGRO.",
          responses={404: {"description": "Estación o lecturas no encontradas"}}) 
def obtener_riesgo(id: int, db: Session = Depends(get_db)):
    
    #Logica implementada
    # 1. Buscar la última lectura de la estación
    lectura = db.query(models.LecturaDB).filter(models.LecturaDB.estacion_id == id).order_by(models.LecturaDB.id.desc()).first()
    
    if not lectura:
        raise HTTPException(status_code=404, detail="Estación no encontrada")

    # 2. Lógica del Motor de Reglas (Umbrales de ejemplo)
    valor = lectura.valor
    if valor < 0.4:
        estado = "NORMAL"
    elif 0.4 <= valor < 0.7:
        estado = "ALERTA"
    else:
        estado = "PELIGRO" 

    return {
        "estacion_id": id,
        "ultima_lectura": valor,
        "estado": estado,
        "mensaje": f"El sistema reporta un estado de {estado}"
    }


#                                                     --- NUEVOS ENDPOINTS Reto: Documentación de Endpoints Avanzados ---

@app.get("/estaciones/{id}/historial", tags=["Reportes Históricos"], 
          summary="Obtener historial de lecturas", 
          description="Realiza cálculos estadísticos: conteo total y promedio de valores capturados.",
          responses={404: {"description": "Estación no encontrada"}}) 
def obtener_historial(id: int, db: Session = Depends(get_db)):
    # Verificamos si existe la estación
    estacion = db.query(models.EstacionDB).filter(models.EstacionDB.id == id).first()
    if not estacion:
        raise HTTPException(status_code=404, detail="Estación no encontrada")
    
    # Cálculos estadísticos
    conteo = db.query(func.count(models.LecturaDB.id)).filter(models.LecturaDB.estacion_id == id).scalar()
    promedio = db.query(func.avg(models.LecturaDB.valor)).filter(models.LecturaDB.estacion_id == id).scalar()
    
    return {
        "estacion": estacion.nombre,
        "estadisticas": {
            "total_lecturas": conteo,
            "valor_promedio": promedio if promedio else 0
        }
    }

@app.get("/reportes/criticos", tags=["Auditoria"], 
          summary="Listado de reportes críticos", 
          description="Filtra lecturas que superan un umbral de alerta definido por el usuario.")
def reportes_criticos(umbral: float = 0.7, db: Session = Depends(get_db)):
    criticos = db.query(models.LecturaDB).filter(models.LecturaDB.valor >= umbral).all()
    return {"umbral_aplicado": umbral, "total_criticos": len(criticos), "datos": criticos}


#El Desafío: Crear el endpoint GET /estaciones/stats

@app.get("/estaciones/stats", tags=["Auditoria"], 
          summary="Resumen ejecutivo del sistema", 
          description="Muestra una vista general de la infraestructura y el flujo de datos actual.") 

def obtener_stats(db: Session = Depends(get_db)):
    return crud.obtener_reporte_stats(db) 