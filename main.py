import threading
import queue
import time
import random
from datetime import datetime

# ---------------------------------------------------------
# RECURSOS COMPARTIDOS Y ESTADOS INICIALES (RF-01)
# ---------------------------------------------------------
inventario = {
    "P001": {"nombre": "Teclado mecánico", "stock": 12},
    "P002": {"nombre": "Mouse inalámbrico", "stock": 18},
    "P003": {"nombre": "Audífonos USB", "stock": 10},
    "P004": {"nombre": "Cámara web", "stock": 8},
    "P005": {"nombre": "Monitor de 24 pulgadas", "stock": 6}
}

cola_pedidos = queue.Queue()

inventario_lock = threading.Lock()         
evento_detener_monitor = threading.Event() 


aprobados = 0
rechazados = 0
fallidos = 0
trabajadores_activos = 0

def timestamp():
    """Devuelve la hora exacta con milisegundos."""
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]

# ---------------------------------------------------------
# LÓGICA DE LOS HILOS TRABAJADORES (RF-03, RF-04, RF-05, RF-06, RF-08)
# ---------------------------------------------------------
def trabajador(id_trabajador):
    global aprobados, rechazados, fallidos, trabajadores_activos

    while True:
        try:
           
            pedido = cola_pedidos.get_nowait()
        except queue.Empty:
           
            break

        
        with inventario_lock:
            trabajadores_activos += 1

        print(f"[{timestamp()}] [{id_trabajador}] Inicia pedido {pedido.get('id', 'N/A')} | Cliente: {pedido.get('cliente', 'N/A')}")

        
        time.sleep(random.uniform(0.5, 2.0))

        if not pedido.get("id") or not pedido.get("producto") or pedido.get("cantidad", 0) <= 0:
            with inventario_lock:
                fallidos += 1
                trabajadores_activos -= 1
                print(f"[{timestamp()}] [{id_trabajador}] ERROR | Pedido mal formado: {pedido}")
            cola_pedidos.task_done()
            continue

        prod_id = pedido["producto"]
        cant_solicitada = pedido["cantidad"]

        # -----------------------------------------------------
        # SECCIÓN CRÍTICA (RF-05 / CP-02 / CP-03)
        # -----------------------------------------------------
        with inventario_lock:
            if prod_id in inventario and inventario[prod_id]["stock"] >= cant_solicitada:
                
                inventario[prod_id]["stock"] -= cant_solicitada
                aprobados += 1
                print(f"[{timestamp()}] [{id_trabajador}] {pedido['id']} APROBADO | {prod_id}: -{cant_solicitada} unids | Cliente: {pedido['cliente']}")
            else:
               
                rechazados += 1
                motivo = "Producto inexistente" if prod_id not in inventario else f"Stock insuficiente en {prod_id}"
                print(f"[{timestamp()}] [{id_trabajador}] {pedido['id']} RECHAZADO | Motivo: {motivo} | Cliente: {pedido['cliente']}")

            trabajadores_activos -= 1
        # -----------------------------------------------------

        cola_pedidos.task_done()

# ---------------------------------------------------------
# LÓGICA DEL HILO MONITOR (RF-07)
# ---------------------------------------------------------
def monitor():
    while not evento_detener_monitor.is_set():
        time.sleep(1.5)
        with inventario_lock:
            pendientes = cola_pedidos.qsize()
            print(f"   >>> [MONITOR] Pendientes: {pendientes} | Aprobados: {aprobados} | Rechazados: {rechazados} | Fallidos: {fallidos} | Activos: {trabajadores_activos}")

# ---------------------------------------------------------
# HILO PRINCIPAL Y ORQUESTACIÓN (RF-01, RF-09, RF-10)
# ---------------------------------------------------------
if __name__ == "__main__":
    tiempo_inicio = time.time()

    # 1. Carga de 20 pedidos de prueba (CP-01 a CP-04)
    pedidos_iniciales = [
        {"id": "ORD-001", "cliente": "Ana López", "producto": "P001", "cantidad": 2},
        {"id": "ORD-002", "cliente": "Carlos Ruiz", "producto": "P002", "cantidad": 3},
        {"id": "ORD-003", "cliente": "Mario Pérez", "producto": "P003", "cantidad": 1},
        {"id": "ORD-004", "cliente": "Sofia Gómez", "producto": "P004", "cantidad": 2},
        {"id": "ORD-005", "cliente": "Luis Torres", "producto": "P005", "cantidad": 1},
        {"id": "ORD-006", "cliente": "Elena Blanco", "producto": "P001", "cantidad": 4},
        {"id": "ORD-007", "cliente": "David Reyes", "producto": "P002", "cantidad": 5},
        {"id": "ORD-008", "cliente": "Carmen Vega", "producto": "P003", "cantidad": 2},
        {"id": "ORD-009", "cliente": "Pedro Diaz", "producto": "P004", "cantidad": 3},
        {"id": "ORD-010", "cliente": "Lucia Morales", "producto": "P005", "cantidad": 2},
        {"id": "ORD-011", "cliente": "Jorge Soto", "producto": "P001", "cantidad": 5},
        {"id": "ORD-012", "cliente": "Marta Cruz", "producto": "P001", "cantidad": 3},
        {"id": "ORD-013", "cliente": "Raul Castro", "producto": "P002", "cantidad": 10},
        {"id": "ORD-014", "cliente": "Sara Ortiz", "producto": "P003", "cantidad": 7},
        {"id": "ORD-015", "cliente": "Cliente Excesivo", "producto": "P005", "cantidad": 50},
        {"id": "ORD-016", "cliente": "Cliente Tardio 1", "producto": "P004", "cantidad": 10},
        {"id": "ORD-017", "cliente": "Cliente Tardio 2", "producto": "P003", "cantidad": 5},
        {"id": "ORD-018", "cliente": "Cliente Error 1", "producto": "P001", "cantidad": -2},
        {"id": "", "cliente": "Cliente Sin ID", "producto": "P002", "cantidad": 1},
        {"id": "ORD-020", "cliente": "Cliente Error 2", "producto": "", "cantidad": 1}
    ]

    for p in pedidos_iniciales:
        cola_pedidos.put(p)

    print("====================================================================")
    print(" INICIANDO SIMULADOR DE PEDIDOS NOVATECH - SISTEMA CONCURRENTE")
    print("====================================================================\n")

    
    hilo_monitor = threading.Thread(target=monitor, name="Hilo-Monitor")
    hilo_monitor.start()

    trabajadores = []
    for i in range(1, 4):
        t = threading.Thread(target=trabajador, args=(f"WORKER-{i}",), name=f"Worker-{i}")
        trabajadores.append(t)
        t.start()

    for t in trabajadores:
        t.join()

    
    evento_detener_monitor.set()
    hilo_monitor.join()

    tiempo_total = time.time() - tiempo_inicio

    # 6. RESUMEN FINAL
    print("\n--------------------------------------------------------------------")
    print("RESUMEN FINAL DE EJECUCIÓN")
    print("--------------------------------------------------------------------")
    print(f"Pedidos Procesados Totales : {aprobados + rechazados + fallidos}")
    print(f"  - Aprobados              : {aprobados}")
    print(f"  - Rechazados (Stock)     : {rechazados}")
    print(f"  - Fallidos (Mal formados): {fallidos}")
    print(f"Tiempo Total de Ejecución  : {tiempo_total:.2f} segundos")
    print(f"Hilos finalizados          : {len(trabajadores) + 1}/4 (3 Workers + 1 Monitor)")
    print("\nEstado Final del Inventario:")
    for cod, info in inventario.items():
        print(f"  * [{cod}] {info['nombre']:<22} | Quedan: {info['stock']} unidades")
    print("====================================================================")