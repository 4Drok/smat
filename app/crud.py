from sqlalchemy.orm import Session
from sqlalchemy import func
from . import models

def obtener_reporte_stats(db: Session):
    # 1. Total de estaciones monitoreadas 
    total_estaciones = db.query(models.EstacionDB).count()
    
    # 2. Cantidad total de lecturas procesadas 
    total_lecturas = db.query(models.LecturaDB).count()
    
    # 3. Identificación del punto crítico máximo (valor más alto) 
    # Hacemos un JOIN para obtener el nombre de la estación junto al valor
    punto_maximo = db.query(
        models.LecturaDB.valor, 
        models.EstacionDB.nombre
    ).join(models.EstacionDB).order_by(models.LecturaDB.valor.desc()).first()


    return {
        "resumen_ejecutivo": {
            "infraestructura_activa": total_estaciones,
            "flujo_datos_total": total_lecturas,
            "punto_critico_maximo": {
                "valor": punto_maximo[0] if punto_maximo else 0,
                "estacion": punto_maximo[1] if punto_maximo else "N/A" # Aquí debe ir la variable, no un string "Nombre"
            }
        }
    }