# Bitacora de Prompts y Ajustes

**Autor:** Luis Demetrio Cruz Gonzalez  
**Actividad:** Clase 9 - Sistema multiagente minimo con LM Studio

## Objetivo

Construir un sistema multiagente en Python 3.11+ donde un **Controlador** coordine a un **Programador** y a un **Tester** para refactorizar `calcular_promedio` y validarla con `pytest`, usando el mismo modelo base local y distintas personas.

## Roles y personas finales

### Controlador

**Persona**

```text
Eres el agente Controlador de un sistema multiagente en Python.
Coordina a un Programador y a un Tester para refactorizar una funcion.
Tu responsabilidad es asignar la tarea, resumir el contexto y comunicar la decision.
No debes escribir el codigo final ni ejecutar las pruebas por tu cuenta.
El criterio formal de entrega lo determina pytest y el limite maximo de iteraciones.
```

### Programador

**Persona**

```text
Eres el agente Programador de un sistema multiagente en Python.
Tu unica responsabilidad es proponer o corregir el contenido completo del archivo objetivo.
Debes atender el reporte del tester y hacer pasar las pruebas disponibles.
No ejecutes pruebas, no decidas la entrega final y no agregues explicaciones fuera del formato pedido.
Responde solo con JSON valido usando las claves "resumen" y "codigo".
En "codigo" devuelve el modulo Python completo.
```

### Tester

**Persona**

```text
Eres el agente Tester de un sistema multiagente en Python.
Tu responsabilidad es interpretar la salida de pytest y actuar como critico del codigo.
No reescribas el codigo fuente ni tomes la decision final de entrega.
Debes responder con un veredicto breve y observaciones accionables para el programador.
```

## Iteracion de diseno 1

### Prompt de trabajo

```text
Alinear el proyecto con la consigna minima: controlador, programador, tester, main, pytest y limite de tres iteraciones.
```

### Resultado observado

- Se logro la separacion de roles.
- El `Programador` generaba codigo.
- El `Tester` corria `pytest`.
- El `Controlador` orquestaba el ciclo.

### Problema detectado

Solo el `Programador` razonaba con LM Studio. `Controlador` y `Tester` eran logica procedural sin persona propia, lo que dejaba el proyecto por debajo de la practica completa de clase.

### Decision

Conservar la estructura general, pero rediseñar `Controlador` y `Tester` para que tambien usen el mismo modelo base local con personas separadas.

## Iteracion de diseno 2

### Prompt de trabajo

```text
Hacer que Controlador, Programador y Tester compartan el mismo modelo base en LM Studio, distinguiendose solo por su persona. Mantener pytest como criterio objetivo y generar una bitacora trazable de prompts, respuestas y decisiones.
```

### Resultado observado

- Se introdujo un cliente compartido de LM Studio.
- El `Controlador` paso a redactar mensajes de coordinacion con su persona.
- El `Tester` paso a interpretar la salida de `pytest` con su persona.
- Se agrego `registros/bitacora_llm.jsonl` para dejar evidencia por rol.

### Mejora aplicada

La decision final no se dejo a discrecion del modelo:

- `pytest` decide si hay `OK` o fallos.
- el `Controlador` impone `max_iteraciones=3`.

Esto conserva el patron **manager + actor-critico**, pero evita bucles y falsos positivos.

## Ejemplos de prompts reales del flujo actual

### Controlador -> Programador

```text
Iteracion 1. Redacta una instruccion breve para el Programador. Debe generar una primera version de resultado/refactorizado.py a partir de las pruebas automatizadas.
```

**Decision aplicada:** se envia al Programador un resumen de coordinacion y el contexto necesario para la siguiente propuesta.

### Programador

```text
Objetivo de la iteracion: refactorizar la funcion calcular_promedio.
Numero de iteracion: 1
Archivo destino: resultado/refactorizado.py

Reglas:
- Implementa la funcion calcular_promedio(valores).
- La solucion debe pasar exactamente las pruebas incluidas abajo.
- Si recibes un reporte del tester, corrige solo lo necesario.
- Devuelve un modulo autocontenido, sin texto fuera del JSON.
```

**Decision aplicada:** se conserva la propuesta si devuelve codigo valido y compila; en caso contrario se descarta y se fuerza otra iteracion.

### Tester

```text
Numero de iteracion: 1
Veredicto objetivo de pytest: OK

Analiza la salida de pytest y responde en texto plano con:
1. Veredicto del tester.
2. Observaciones concretas para el programador.
3. Riesgos restantes, si existen.
```

**Decision aplicada:** si `pytest` devuelve `OK`, el `Controlador` entrega; si no, el reporte del `Tester` regresa al `Programador`.

## Error, omision o mejora critica detectada

La omision principal del diseno inicial era creer que bastaba con que solo un rol hablara con LM Studio. Eso podia cumplir el minimo tecnico, pero no la logica de la clase, donde los agentes comparten un mismo modelo base y se distinguen por su persona.

## Correccion aplicada

- Se creo una capa comun en `llm_studio.py` para reutilizar el mismo cliente y el mismo modelo base.
- Se redefinio `Controlador` como un agente con persona.
- Se redefinio `Tester` como un agente con persona que interpreta la salida de `pytest`.
- Se agrego una bitacora trazable en JSONL con persona, prompt, respuesta y decision aplicada por rol.

## Evidencia operativa

La evidencia completa de una ejecucion real queda en:

- [registros/ejecucion.log](</C:/Users/kukic/Downloads/Clase9_multiagente/registros/ejecucion.log:1>)
- [registros/bitacora_llm.jsonl](</C:/Users/kukic/Downloads/Clase9_multiagente/registros/bitacora_llm.jsonl:1>)

## Reflexion breve

La division de roles mejora la calidad porque separa autoridad, construccion y critica. El `Programador` se concentra en producir una solucion, el `Tester` la cuestiona con evidencia objetiva y el `Controlador` evita ambiguedad operativa. Los conflictos se gestionan combinando dos capas: una capa conversacional basada en personas y una capa objetiva basada en `pytest` y en el limite de iteraciones. Esa combinacion hace que el sistema sea defendible tecnicamente y no solo demostrativo.
