import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_crear_estacion():
    # Limpiamos/aseguramos un ID nuevo para evitar el error UNIQUE constraint
    response = client.post("/estaciones/", json={
        "id": 1,
        "nombre": "Estación Rímac",
        "ubicacion": "Chosica"
    })
    assert response.status_code == 201
    assert response.json()["data"]["nombre"] == "Estación Rímac"

def test_registrar_lectura():
    # Sincronizado con el mensaje de main.py
    response = client.post("/lecturas/", json={
        "estacion_id": 1,
        "valor": 12.5
    })
    assert response.status_code == 201
    assert response.json()["status"] == "Lectura guardada"

def test_riesgo_peligro():
    # Registro de estación y lectura crítica
    client.post("/estaciones/", json={"id": 10, "nombre": "Volcán Sabancaya", "ubicacion": "La Oroya"})
    client.post("/lecturas/", json={"estacion_id": 10, "valor": 25.5})

    response = client.get("/estaciones/10/riesgo")
    assert response.status_code == 200
    # Usamos 'estado' según el motor de reglas profesional
    assert response.json()["estado"] == "PELIGRO"

def test_estacion_no_encontrada():
    # El mensaje debe ser identico al detail de la HTTPException en main.py
    response = client.get("/estaciones/999/riesgo")
    assert response.status_code == 404
    assert response.json()["detail"] == "Estación no encontrada"

def test_historial_y_promedio():
    # Registro de estacion 20
    client.post("/estaciones/", json={"id": 20, "nombre": "Volcán Sabancaya", "ubicacion": "La Oroya"})

    # Registro de 3 lecturas: Promedio esperado = 20.0
    client.post("/lecturas/", json={"estacion_id": 20, "valor": 10.0})
    client.post("/lecturas/", json={"estacion_id": 20, "valor": 20.0})
    client.post("/lecturas/", json={"estacion_id": 20, "valor": 30.0})

    response = client.get("/estaciones/20/historial")
    data = response.json()

    assert response.status_code == 200
    # Sincronizado con la estructura de objeto 'estadisticas'
    assert data["estadisticas"]["total_lecturas"] == 3
    assert data["estadisticas"]["valor_promedio"] == 20.0

def test_dashboard_stats():
    # Reto Final: Dashboard de Auditoría [cite: 56, 58]
    # Insertamos datos controlados para validar la aritmética [cite: 68]
    client.post("/estaciones/", json={"id": 50, "nombre": "Volcán Sabancaya", "ubicacion": "La Oroya"})
    client.post("/lecturas/", json={"estacion_id": 50, "valor": 0.45})
    client.post("/lecturas/", json={"estacion_id": 50, "valor": 30.0}) 

    response = client.get("/estaciones/stats")
    data = response.json()

    assert response.status_code == 200
    # Verificacion de infraestructura y flujo de datos
    assert data["resumen_ejecutivo"]["infraestructura_activa"] >= 1 
    assert data["resumen_ejecutivo"]["flujo_datos_total"] >= 2
    # Verificacion del punto crítico máximo [cite: 67]
    assert data["resumen_ejecutivo"]["punto_critico_maximo"]["valor"] == 30.0
    assert data["resumen_ejecutivo"]["punto_critico_maximo"]["estacion"] == "Volcán Sabancaya"