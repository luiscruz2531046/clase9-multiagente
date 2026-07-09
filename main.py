"""
Entrada principal para ejecutar el sistema multiagente.
"""

from controlador import Controlador


if __name__ == "__main__":
    controlador = Controlador(max_iteraciones=3)
    exito = controlador.ejecutar()

    if exito:
        print("\nResultado final: funcion refactorizada y pruebas aprobadas.")
    else:
        print("\nResultado final: no se logro aprobar dentro del limite de iteraciones.")
