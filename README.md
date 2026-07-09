# Clase 9 - Sistema Multiagente con LM Studio

**Autor:** Luis Demetrio Cruz Gonzalez  
**Actividad:** Sistema multiagente con controlador, programador y tester  
**Lenguaje:** Python 3.11 o superior

## Descripcion

Este proyecto implementa un sistema multiagente minimo para refactorizar la funcion `calcular_promedio` y validarla con `pytest`.

El sistema usa **un mismo modelo base local** servido por **LM Studio** para los tres roles:

- **Controlador**
- **Programador**
- **Tester**

La diferencia entre ellos no es el modelo, sino su **persona** o mensaje de sistema. Esa es la idea central de la practica de la clase.

## Patron de coordinacion

El proyecto implementa un patron **manager con elementos de actor-critico**:

1. **Controlador** recibe la meta, resume el contexto y decide cuando entregar.
2. **Programador** genera o corrige `resultado/refactorizado.py`.
3. **Tester** ejecuta `pytest`, interpreta el resultado con su persona y devuelve un reporte.

El criterio formal de entrega no depende de una opinion libre del modelo, sino de dos reglas objetivas:

- `pytest` debe devolver `OK`
- el flujo se corta en un maximo de `3` iteraciones

## Estructura

```text
Clase9_multiagente/
|-- controlador.py
|-- programador.py
|-- tester.py
|-- llm_studio.py
|-- bitacora_llm.py
|-- main.py
|-- LM.md
|-- README.md
|-- bitacora.md
|-- requirements.txt
|-- registros/
|   |-- ejecucion.log
|   `-- bitacora_llm.jsonl
|-- resultado/
|   `-- refactorizado.py
`-- tests/
    |-- test_refactorizado.py
    |-- test_programador.py
    `-- test_tester.py
```

## Configuracion de LM Studio

Configuracion por defecto:

- Endpoint: `http://127.0.0.1:1234/v1`
- Modelo: `qwen/qwen3-4b-2507`
- Temperatura: `0.2`

Si necesitas cambiarla:

```powershell
$env:LM_STUDIO_BASE_URL="http://127.0.0.1:1234/v1"
$env:LM_STUDIO_MODEL="qwen/qwen3-4b-2507"
$env:LM_STUDIO_TEMPERATURE="0.2"
$env:LM_STUDIO_API_KEY="lm-studio"
```

Los detalles formales del modelo usado quedaron documentados en [LM.md](</C:/Users/kukic/Downloads/Clase9_multiagente/LM.md:1>).

## Instalacion

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Ejecucion

```powershell
python main.py
```

La consola muestra el intercambio entre agentes con colores ANSI. Ademas se generan dos evidencias:

- [registros/ejecucion.log](</C:/Users/kukic/Downloads/Clase9_multiagente/registros/ejecucion.log:1>): conversacion limpia entre agentes
- [registros/bitacora_llm.jsonl](</C:/Users/kukic/Downloads/Clase9_multiagente/registros/bitacora_llm.jsonl:1>): persona, prompt, respuesta y decision aplicada por cada rol LLM

## Pruebas

```powershell
pytest tests -q
```

## Roles y responsabilidades

- **Controlador:** coordina, resume contexto, limita iteraciones y decide entrega.
- **Programador:** propone y corrige el modulo Python completo.
- **Tester:** ejecuta `pytest`, interpreta resultados y critica la propuesta.

## Gestion de conflictos

La gestion de conflictos sigue dos capas:

1. **Capa objetiva:** `pytest` y el limite de iteraciones cortan ambiguedades.
2. **Capa de critica:** el `Tester` explica por que acepta o rechaza una propuesta y el `Controlador` devuelve ese reporte al `Programador`.

## Evidencia para la practica

El repo ya contiene lo que pide la consigna:

- Modulos separados por rol
- `main.py` con caso de ejemplo
- Pruebas ejecutables con `pytest`
- Registro de mensajes entre agentes
- Bitacora de prompts y respuestas
- Documento de configuracion del modelo local
- Reflexion y justificacion en [bitacora.md](</C:/Users/kukic/Downloads/Clase9_multiagente/bitacora.md:1>)
