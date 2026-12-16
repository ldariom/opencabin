# Visión de opencabin

| Campo | Valor |
| --- | --- |
| Estado | Propuesta. Lo que ya funciona está en [Qué hay hoy y qué falta](#qué-hay-hoy-y-qué-falta) |
| Fecha | 2026-12-15 |
| Otros idiomas | [English](../en/vision.md) |

opencabin es una cabina local para trabajar con agentes de programación. Eliges qué agente hace el trabajo, local o remoto, y alrededor del chat tienes herramientas para seguir la conversación y conservar su contexto.

## El problema

- **Cada agente vive en su programa.** Pasar de un modelo local a Claude Code obliga a cambiar de ventana y a dejar atrás la conversación.
- **Las respuestas son largas.** Después de varios turnos cuesta recordar qué se pidió, qué se respondió y qué está esperando una decisión.
- **Las conversaciones no se conocen entre sí.** Lo que se decide en una hay que copiarlo a mano en la otra.

## El modelo: cabina, agentes y herramientas

| Pieza | Qué es |
| --- | --- |
| **Cabina** | El lugar donde trabajas: proyecto, sesiones, chat, cambios y aprobaciones |
| **Agente** | Quien hace el trabajo en cada sesión. Puede ser local o remoto |
| **Herramientas** | Lo que te ayuda mientras conversas, sea cual sea el agente |

El modelo que usa una herramienta no tiene por qué ser el del chat. Por ejemplo, Claude puede hacer el trabajo mientras un modelo local resume sus respuestas.

## Qué extiende de GraviQwen 4

[GraviQwen 4](https://github.com/0utKast/graviqwen4-local), de 0utKast, demuestra que se puede programar con un agente en el propio equipo y sin pagar por token. opencabin conserva ese agente y su cabina, y los abre a otros agentes.

| En GraviQwen 4 | En opencabin |
| --- | --- |
| Un agente: Qwen, en tu equipo | Varios agentes: Qwen sigue, y se suma Claude Code |
| El modelo local hace el trabajo | El modelo local puede hacer el trabajo o ayudar a seguir el de otro agente |
| Un resumen automático cuando la sesión es muy larga | Un resumen de cada pregunta y su respuesta |
| Sesiones independientes | Grupos de conversaciones que comparten contexto |

Los arreglos que también sirvan a GraviQwen 4 se proponen en su repositorio.

## Claude Code como agente del chat

La cabina abre el Claude Code que la persona ya tiene instalado y le pasa los mensajes. La respuesta, las herramientas que usa y los permisos que pide se ven en la cabina.

- **Cuenta:** cada persona usa su propia instalación y su propia cuenta. Con un plan de suscripción, el uso [cuenta para los límites de ese plan](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan).
- **Inicio de sesión:** se hace en Claude Code, no en opencabin. opencabin no lo ofrece ni guarda credenciales, y usa el programa sin modificar, como piden las [condiciones de Anthropic](https://code.claude.com/docs/en/legal-and-compliance).
- **Modelo:** Sonnet 5.5 por defecto, y se puede cambiar. Requiere [Claude Code 2.1.284 o posterior](https://code.claude.com/docs/en/model-config).

opencabin es un proyecto independiente, sin relación con Anthropic.

Más adelante se podrán añadir otros agentes, como Copilot CLI y Codex.

## Las herramientas

### 1. Resumen de cada turno

Junto a cada pregunta y su respuesta aparecen unas pocas líneas:

> **Pediste:** que las pruebas no dependan de la red.
> **Respondió:** ha sustituido las llamadas reales por datos guardados en 3 archivos. Las pruebas pasan.
> **Te toca:** decidir si se borran los datos antiguos.

El modelo que escribe el resumen se elige aparte. La respuesta original sigue siempre a la vista.

### 2. Grupos de conversaciones

Un grupo une dos o más conversaciones para que cada una conozca el contexto de las demás, desde su primer mensaje. Pueden ser conversaciones de Claude Code abiertas en sitios distintos, por ejemplo una en VS Code y otra en la consola. Escribas donde escribas, no hace falta poner al día al agente.

Los grupos se crean en una pestaña nueva, **Chats**, junto a las de archivos, sesiones y planes. Primero se le da un nombre al grupo y después se le añaden las conversaciones:

| Modelo | Conversación | |
| --- | --- | --- |
| Sonnet 5.5 ▾ | Conversación abierta en VS Code ▾ | ✓ ✕ |
| Sonnet 5.5 ▾ | Conversación abierta en la consola ▾ | ✓ ✕ |

El modelo elegido determina qué conversaciones se ofrecen: con uno de Claude, las guardadas por Claude Code; con Qwen, las de la cabina.

Por detrás ocurre esto:

1. **Cada conversación tiene una ficha:** objetivo, decisiones, estado y asuntos pendientes. La primera se prepara leyendo la conversación desde el principio, y después se actualiza con cada turno.
2. **Con el primer mensaje tras unirse al grupo,** el agente recibe las fichas de las demás.
3. **Con cada mensaje posterior,** recibe solo lo que ha cambiado desde la última vez.
4. **Si necesita más detalle,** puede pedir el turno original.

No se copia la conversación entera porque llenaría la ventana de contexto y gastaría más.

En las conversaciones abiertas fuera de la cabina, la entrega se hace con los [*hooks*](https://code.claude.com/docs/en/hooks) de Claude Code: antes de cada mensaje consultan a la cabina y añaden el contexto. Si la cabina está cerrada, la conversación sigue con normalidad, pero sin ese contexto.

### 3. Después: preparar el contexto de una tarea

Un agente gasta parte de su trabajo en orientarse: busca archivos, los abre enteros y lee salidas largas. opencabin puede prepararle antes lo que necesita, **como una armadura**: el agente es el mismo, pero llega mejor equipado.

Para recortar la salida de los comandos ya existen herramientas como [RTK](https://github.com/rtk-ai/rtk). Es mejor usarlas que rehacerlas.

## Qué hay hoy y qué falta

| Pieza | Lo que ya funciona, heredado de GraviQwen 4 | Lo que falta |
| --- | --- | --- |
| Cabina | Proyecto, sesiones, chat, cambios, aprobaciones y telemetría | Elegir el agente de cada sesión |
| Agente | Qwen, en tu equipo | Claude Code y otros agentes |
| Resumen | Automático, solo en sesiones muy largas de Qwen | El de cada turno, con el modelo que elijas |
| Grupos | La pestaña Chats y las fichas, añadidas por opencabin | La entrega de las fichas a las demás conversaciones |

## Cómo sabremos que funciona

- **Claude Code en el chat:** la misma tarea se puede lanzar con Qwen y con Claude Code, y en los dos casos se ven la respuesta, las herramientas y los permisos.
- **Resumen:** leyendo solo el resumen se sabe qué queda pendiente. Al compararlo con el original, no falta nada que cambie una decisión.
- **Grupo:** lo que se decide en una conversación se puede preguntar en cualquier otra del grupo sin copiar nada. Si la decisión cambia, las demás responden con la nueva.
- **Coste:** se mide cuántos tokens añade el grupo a cada mensaje.

## Límites

- **Con un agente remoto, el contenido sale del equipo.** Lo mismo pasa con su ficha: unir una conversación local con una de Claude envía la ficha local a Anthropic. La cabina debe avisar antes.
- **Un resumen puede equivocarse.** Puede omitir algo importante o entenderlo mal, y la ficha hereda ese error. Por eso cada dato conserva el turno del que sale.
- **Conocer el contexto no es recordarlo todo.** El agente recibe la ficha, no la conversación completa.
- **Los cambios llegan con el siguiente mensaje.** Una respuesta que ya está en marcha no se entera de lo que pasa en las demás conversaciones.
- **Las condiciones de los planes pueden cambiar.** El uso de una suscripción desde otros programas depende de cada proveedor.

## Decisiones abiertas

- **Modelo de los resúmenes.** Propuesta: Qwen, porque no gasta el plan ni envía nada fuera.
- **Conversaciones de proyectos distintos.** Propuesta: permitirlas, mostrando primero las del proyecto abierto y siempre la carpeta de cada una.
- **Contradicciones.** Si dos conversaciones deciden cosas opuestas, mostrar ambas con su fecha y que decida la persona.
- **Una conversación en varios grupos.** Propuesta: solo en uno a la vez, para saber siempre qué contexto recibe.

El seguimiento está en el [backlog](../../BACKLOG.md).
