from numbers import Real

def calcular_promedio(valores):
    """
    Calcula el promedio de una secuencia de números.

    Parámetros
    ----------
    valores : list | tuple
        Colección de valores numéricos.

    Retorna
    -------
    float
        Promedio redondeado a dos decimales.

    Lanza
    -----
    ValueError
        Si la lista está vacía.
    TypeError
        Si la entrada no es una lista/tupla o contiene valores no numéricos.
    """
    if not isinstance(valores, (list, tuple)):
        raise TypeError("La entrada debe ser una lista o tupla de números.")
    
    if len(valores) == 0:
        raise ValueError("No se puede calcular el promedio de una lista vacía.")
    
    if not all(isinstance(valor, Real) for valor in valores):
        raise TypeError("Todos los elementos deben ser numéricos.")
    
    return round(sum(valores) / len(valores), 2)
