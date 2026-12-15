# Backlog de opencabin — 2026-12-15

La referencia es la [visión](docs/es/vision.md). Aquí va solo lo cerrado y lo pendiente.

## Decisiones cerradas

| # | Decisión | Resultado |
| --- | --- | --- |
| D1 | Nombre del proyecto (2026-12-15) | opencabin. El repositorio ya está renombrado en GitHub. Antes se probó `localharness`, descartado porque ya lo usa [ahwurm/localharness](https://github.com/ahwurm/localharness) |
| D2 | Relación con la base (2026-12-15) | Sigue siendo un fork de [0utKast/graviqwen4-local](https://github.com/0utKast/graviqwen4-local), para darle visibilidad. No usar «Leave fork network»: es permanente |
| D3 | Enfoque (2026-12-15) | Arnés local que da contexto adelgazado a agentes de frontera, en el momento en que lo necesitan |

## Nombre y documentación

- [x] **B-001** Buscar un nombre más adecuado para el proyecto (D1).
- [ ] **B-002** Traer los 2 commits nuevos de la base: botón «Copiar» en código y comandos, y enlaces nuevos del portal.
- [ ] **B-003** Actualizar la descripción y la web del repositorio en GitHub, que aún son las de GraviQwen 4.
- [ ] **B-004** Cambiar el nombre en la interfaz, el lanzador `.bat`, el acceso directo y el banner. Esperar a que se resuelva el [PR 1 de la base](https://github.com/0utKast/graviqwen4-local/pull/1) y hacerlo en un commit aparte.
- [ ] **B-005** Decidir si `docs/es/README.md` pasa a ser un enlace: hoy repite casi entero el README de la raíz.
- [x] **B-006** Revisar el nombre `localharness`: sustituido por `opencabin`, libre en PyPI y npm el 2026-12-15 (D1).

## Primer caso de entrega de contexto

Gate: en una tarea repetida con y sin opencabin, el agente de frontera gasta menos tokens y no la resuelve peor.

- [ ] **B-010** Elegir el primer caso. Propuesta: salidas largas de pruebas y compilaciones.
- [ ] **B-011** Elegir el primer agente de frontera y si el contexto se pide o se adelanta.
- [ ] **B-012** Definir el paquete de contexto: contenido, fuentes, versión y lo que se deja fuera.
- [ ] **B-013** Definir qué puede salir del equipo sin revisión manual y qué no.
- [ ] **B-014** Medir el punto de partida: tokens, tiempo y resultado del agente sin opencabin.
