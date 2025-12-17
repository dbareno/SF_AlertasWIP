from data_loader.importer import *
import os
import sys
import pandas as pd

"""
Script principal para ejecutar distintas funcionalidades de automatización CNC:

Opciones disponibles:
- ConsultaMecanizados: Analiza archivos sin programar, alinea y transforma piezas para máquina 33.5.
- Topes23: Similar a lo anterior, pero para máquina 23 (TopesLateralesM23).
- WIP: Ejecuta el auditor de WIP CNC y genera alertas si hay tiempo insuficiente.
- WIPPC: Ejecuta análisis de tiempos de mecanizado en el plan de corte.
"""




def main(opcion):
    if opcion == "Piezas_quietas_BP":
        print("Alertas piezas quietas BP")
        alerta = alerta_piezas_quietas()
        alerta.ejecutar()
    elif opcion == "Piezas_quietas_BB":
        print("Alertas piezas quietas BB")
        alerta_BB = alerta_piezas_quietas_BB()
        alerta_BB.ejecutar()
    elif opcion == "otro":
        print("Entraste al codigo otro")


    else:
        print(f"Opción no válida: {opcion}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Debes ingresar una opción. Ejemplo:")
        print("python main.py ConsultaMecanizados")
        sys.exit(1)

    opcion = sys.argv[1]
    main(opcion)
