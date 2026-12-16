# Backlog de opencabin — 2026-12-15

La referencia es la [visión](docs/es/vision.md). Aquí va solo lo cerrado y lo pendiente.

## Decisiones cerradas

| # | Decisión | Resultado |
| --- | --- | --- |
| D1 | Nombre del proyecto (2026-12-15) | opencabin. El repositorio ya está renombrado en GitHub. Antes se probó `localharness`, descartado porque ya lo usa [ahwurm/localharness](https://github.com/ahwurm/localharness) |
| D2 | Relación con la base (2026-12-15) | Sigue siendo un fork de [0utKast/graviqwen4-local](https://github.com/0utKast/graviqwen4-local), para darle visibilidad. No usar «Leave fork network»: es permanente |
| D3 | Enfoque (2026-12-15) | Cabina local para trabajar con agentes locales y remotos, con herramientas alrededor del chat. Entregar contexto adelgazado, el primer enfoque, pasa a ser una de esas herramientas |
| D4 | Orden de trabajo (2026-12-15) | 1) Claude Code como agente del chat. 2) Resumen de cada turno. 3) Grupos de conversaciones. Lo demás, después |
| D5 | Cuenta de Claude (2026-12-15) | Se usa el Claude Code instalado, sin modificar y con la cuenta de cada persona. opencabin no ofrece el inicio de sesión ni guarda credenciales |
| D6 | Modelo del chat con Claude (2026-12-15) | Sonnet 5.5 por defecto, con opción de cambiarlo |
| D7 | Cómo se vinculan las conversaciones (2026-12-15) | Por grupos de dos o más, desde una pestaña nueva, «Chats». Valen las conversaciones de Claude Code abiertas fuera de la cabina, como en VS Code o en la consola |
| D8 | Diseño de la pestaña «Chats» (2026-12-15) | Validado sobre boceto. El modelo de la fila solo filtra la lista de conversaciones, ✓ aparece cuando hay algo que confirmar y los botones del grupo van arriba, junto al nombre. Primero se crea el grupo, solo con el nombre, y después se le añaden las conversaciones (2026-12-16). Se construye antes que Claude Code en el chat |

## Nombre y documentación

- [x] **B-001** Buscar un nombre más adecuado para el proyecto (D1).
- [x] **B-002** Traer los 2 commits nuevos de la base: botón «Copiar» en código y comandos, y enlaces nuevos del portal.
- [ ] **B-003** Actualizar la descripción y la web del repositorio en GitHub, que aún son las de GraviQwen 4.
- [ ] **B-004** Cambiar el nombre en la interfaz, el lanzador `.bat`, el acceso directo y el banner. Esperar a que se resuelva el [PR 1 de la base](https://github.com/0utKast/graviqwen4-local/pull/1) y hacerlo en un commit aparte.
- [ ] **B-005** Decidir si `docs/es/README.md` pasa a ser un enlace: hoy repite casi entero el README de la raíz.
- [x] **B-006** Revisar el nombre `localharness`: sustituido por `opencabin`, libre en PyPI y npm el 2026-12-15 (D1).

## 1. Claude Code como agente del chat

Gate: la misma tarea se puede lanzar desde la cabina con Qwen y con Claude Code, y en los dos casos se ven la respuesta, las herramientas y los permisos.

- [ ] **B-020** Definir la interfaz común de agente y pasar a ella el agente local, sin cambios visibles y con las pruebas actuales en verde.
- [ ] **B-021** Conector de Claude Code: abre el programa instalado e intercambia mensajes en JSON (`stream-json`). Probarlo primero con un programa simulado: inicio, mensajes, herramientas, cancelación y cierre. En Windows no puede depender de `asyncio.create_subprocess_exec` en el bucle de uvicorn (QW4-EP-007).
- [ ] **B-022** Permisos de Claude Code en un flujo propio: las aprobaciones actuales ejecutan el comando en el backend, y aquí lo ejecuta Claude Code.
- [ ] **B-023** Primera prueba real con Sonnet 5.5. Requiere Claude Code 2.1.284 o posterior.
- [ ] **B-024** Guardar en cada sesión el agente, el modelo y el identificador de la conversación de Claude Code, para poder retomarla.
- [ ] **B-025** Selector de agente en la cabina, con aviso visible cuando el agente es remoto y el contenido sale del equipo.
- [ ] **B-026** Mostrar el uso de contexto y de tokens que comunique Claude Code.

## 2. Resumen de cada turno

Gate: leyendo solo el resumen se sabe qué queda pendiente y, al compararlo con el original, no falta nada que cambie una decisión.

- [ ] **B-030** Definir el formato: qué se pidió, qué se respondió y qué le toca a la persona.
- [ ] **B-031** Generarlo al terminar el turno, sin bloquear el chat y con un modelo configurable. Propuesta: Qwen por defecto. El backend atiende un turno de Qwen cada vez, así que el resumen debe esperar si Qwen está ocupado.
- [ ] **B-032** Guardar el resumen unido a su turno y mostrarlo en el chat, con el original siempre accesible.

## 3. Grupos de conversaciones

Gate: con una conversación abierta en VS Code y otra en la consola, lo que se decide en una se puede preguntar en la otra sin copiar nada, en los dos sentidos. Si la decisión cambia, la otra responde con la nueva.

- [x] **B-040** Pestaña «Chats» junto a Files, Sessions y Plans, con la lista de grupos y un botón «New».
- [x] **B-041** Vista de grupo en el centro de la cabina: una fila por conversación, con casilla de alcance, modelo, conversación, estado de la ficha, confirmar (✓) y quitar (✕). Para crearlo basta el nombre.
- [x] **B-042** Listar las conversaciones guardadas de Claude Code con título, origen y fecha, primero las del proyecto abierto. Se leen de los archivos `.jsonl`, que son los únicos con el origen; su formato es interno y puede cambiar entre versiones.
- [x] **B-043** Ficha de cada conversación: objetivo, decisiones, estado, pendientes y el turno del que sale cada dato. La prepara Qwen, en local, desde el primer mensaje. Lo que el agente propuso y nadie aceptó va a pendientes, no a decisiones.
- [ ] **B-049** Actualizar la ficha al terminar cada turno. Hoy solo se actualiza con la pestaña abierta, cuando la conversación lleva un minuto sin cambios.
- [ ] **B-044** Entregar el contexto con un *hook* HTTP antes de cada mensaje. Solo devuelve fichas ya preparadas, sin llamar al modelo, porque el mensaje espera hasta que responde. La ficha completa va en el primer mensaje y después de compactar; en los demás, solo los cambios. Máximo, 10.000 caracteres por entrega.
- [ ] **B-045** Instalar y quitar el *hook* desde la cabina, con permiso de la persona, porque cambia la configuración de Claude Code. Proteger la consulta con una clave local: el backend no tiene autenticación.
- [x] **B-046** Mostrar el estado de cada fila: preparando, al día, desactualizada, sin mensajes, con Qwen apagado o con error.
- [ ] **B-051** Medir los tokens que suma cada entrega.
- [ ] **B-047** Permitir que el agente pida el turno original, por MCP.
- [ ] **B-048** Mostrar las contradicciones entre conversaciones. El aviso de que la ficha de una conversación local saldrá del equipo ya está hecho.
- [ ] **B-052** Decidir, antes de B-044, si una conversación puede estar en varios grupos. Hoy la cabina lo permite.

## Después

- [ ] **B-050** Añadir Copilot CLI y Codex. Propuesta: [ACP](https://agentclientprotocol.com) (*Agent Client Protocol*), que evita un conector distinto para cada uno.
- [ ] **B-010** Elegir el primer caso de preparación de contexto. Las salidas largas se descartan porque ya las cubren herramientas como [RTK](https://github.com/rtk-ai/rtk). Propuesta: preparar una tarea completa y revisarla antes de entregarla.
- [ ] **B-011** Elegir si ese contexto se pide o se adelanta.
- [ ] **B-012** Definir el paquete de contexto: contenido, fuentes, versión y lo que se deja fuera.
- [ ] **B-013** Definir qué puede salir del equipo sin revisión manual y qué no.
- [ ] **B-014** Medir el punto de partida: tokens, tiempo y resultado del agente sin opencabin.
