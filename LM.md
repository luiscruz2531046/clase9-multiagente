# Configuracion del Modelo Local

- **Modelo base compartido:** `qwen/qwen3-4b-2507`
- **Servidor LM Studio:** `http://127.0.0.1:1234/v1`
- **Temperatura:** `0.2`
- **API key local:** `lm-studio`
- **Superficie usada:** endpoint `chat/completions`

## Roles que comparten el mismo modelo base

1. **Controlador**
2. **Programador**
3. **Tester**

La especializacion de cada agente no se logra cambiando de modelo, sino cambiando su **persona** o mensaje de sistema.

## Notas de operacion

- El `Controlador` usa su persona para resumir contexto y redactar instrucciones.
- El `Programador` usa su persona para devolver solo JSON con el modulo Python completo.
- El `Tester` usa su persona para interpretar la salida de `pytest` y actuar como critico.
- La decision final de entrega sigue siendo objetiva: `pytest` debe devolver `OK`.
