# Visión de opencabin

| Campo | Valor |
| --- | --- |
| Estado | Propuesta. Lo que ya funciona está en [Qué hay hoy y qué falta](#qué-hay-hoy-y-qué-falta) |
| Fecha | 2026-12-15 |
| Otros idiomas | [English](../en/vision.md) |

opencabin es un arnés local para agentes de frontera. Recupera el contexto en tu equipo, lo adelgaza y se lo entrega al agente cuando le hace falta, para que gaste menos tokens en buscar y leer.

## El problema

Un agente de frontera, como Claude Code o Codex, dedica parte de su trabajo a orientarse: busca archivos, los abre enteros y lee salidas largas de pruebas y compilaciones. Todo eso ocupa su ventana de contexto y se paga en tokens, aunque al final solo importen unas pocas líneas.

Buena parte de ese trabajo previo no necesita un modelo de frontera. Lo pueden hacer unas reglas sencillas o un modelo pequeño que corre en tu equipo.

## Una armadura para el agente

opencabin se coloca alrededor del agente, como una armadura. El agente sigue siendo el mismo y decide igual que antes, pero llega a la tarea mejor equipado.

- **No sustituye al agente ni a su programa.** A menudo se llama «arnés» al programa que ejecuta al agente. opencabin es otra capa, que se pone por fuera de ese programa.
- **Sirve para un agente o para varios.** El contexto se prepara una vez, y cada agente recibe solo la parte que necesita para su tarea.
- **No encierra al agente.** Si el contexto recibido no le basta, puede abrir el original.

## Cómo funciona

```text
  tu equipo                                                    proveedor del modelo
┌───────────────────────────────────────────────────────┐    ┌──────────────────────┐
│ recuperar  →  adelgazar  →  autorizar  →  entregar ───┼──→ │  agente de frontera  │
│     ↑                                        │        │    └──────────────────────┘
│     └───────────────── medir ←───────────────┘        │
└───────────────────────────────────────────────────────┘
```

1. **Recuperar:** reunir lo que puede servir para la tarea, como archivos, resultados de búsqueda, salidas de comandos, capturas y decisiones anteriores.
2. **Adelgazar:** quedarse con lo que afecta a la tarea. Primero con reglas y, donde no lleguen, con el modelo local.
3. **Autorizar:** comprobar qué puede salir del equipo.
4. **Entregar:** dar el contexto al agente en el momento en que lo va a usar.
5. **Medir:** comparar lo que gasta el agente con y sin opencabin.

### Qué lleva un paquete de contexto

- **Lo necesario para la tarea**, no un resumen general del proyecto.
- **La fuente de cada dato:** archivo y líneas, o comando ejecutado, para que el agente pueda comprobarlo.
- **La versión de la que sale:** un paquete hecho antes del último cambio puede estar caducado.
- **Lo que se ha dejado fuera**, para que el agente sepa que existe y pueda pedirlo.

## El momento correcto

El contexto puede llegar de dos formas:

- **El agente lo pide.** opencabin ofrece una herramienta de consulta, por ejemplo con MCP, y el agente la llama cuando la necesita.
- **opencabin se adelanta.** Lo entrega en un punto fijo del trabajo, mediante los *hooks* del programa del agente, si los tiene.

| Momento | Qué recibiría el agente |
| --- | --- |
| Al empezar una tarea | Los archivos y las decisiones que le afectan, con sus rutas |
| Antes de editar un archivo | Quién lo usa y qué pruebas lo cubren |
| Al ejecutar un comando con mucha salida | Los errores y las líneas que importan, en lugar del registro completo |
| Al pasar el trabajo a otro agente o a otra sesión | Qué está hecho, qué se ha decidido y qué queda |

Solo se ahorra si el contenido pasa por opencabin **antes** de llegar al agente. Resumir un registro que el agente ya ha leído no recupera esos tokens.

## Qué hay hoy y qué falta

El punto de partida es el agente local de [GraviQwen 4](https://github.com/0utKast/graviqwen4-local), de 0utKast. Ya resuelve una parte de cada paso, pero para su propio uso.

| Paso | Lo que ya funciona | Lo que falta |
| --- | --- | --- |
| Recuperar | El agente local busca y lee archivos, ejecuta comandos y analiza imágenes y vídeos cortos | Hacerlo por encargo de otro agente |
| Adelgazar | Resume sus conversaciones largas y corta las salidas a partir de 12.000 caracteres | Elegir lo importante en vez de cortar por longitud, y conservar la fuente |
| Autorizar | Una persona aprueba comandos y cambios de archivos | Decidir qué contexto puede salir del equipo |
| Entregar | Nada: hay que copiar y pegar | La conexión con el agente de frontera |
| Medir | Velocidad, memoria y contexto del modelo local | Los tokens del agente de frontera |

## Cómo sabremos que funciona

Se repite la misma tarea con y sin opencabin, varias veces, y se compara:

- si la tarea queda bien resuelta;
- los tokens del agente de frontera: entrada, salida y caché por separado, porque no cuestan lo mismo;
- el tiempo total, incluido el que tarda el modelo local en preparar el contexto;
- cuántas veces el agente vuelve a abrir el original porque el paquete no le bastó.

Funciona si el agente gasta menos tokens **sin resolver peor la tarea**. Un paquete pequeño que obliga a releerlo todo no es un ahorro.

## Límites

- **Menos tokens, no cero.** El agente sigue leyendo el paquete y razonando sobre él.
- **El arnés es local; el agente de frontera, no.** Lo que se le entrega sale del equipo hacia su proveedor. Por eso autorizar va antes de entregar, y las claves y los datos privados deben quedarse fuera.
- **El modelo local se equivoca.** Puede omitir algo importante o entenderlo mal. La fuente de cada dato permite detectarlo.

## Decisiones abiertas

- **Primer caso.** Propuesta: las salidas largas de pruebas y compilaciones, porque el ahorro se mide con facilidad y el resultado se comprueba contra el registro original.
- **Primer agente de frontera** que se conecta, y si el contexto se pide o se adelanta.
- **Autorización.** Revisar cada paquete a mano es seguro, pero lento. La alternativa son reglas por proyecto y revisión manual solo para lo que quede fuera de ellas.

El seguimiento está en el [backlog](../../BACKLOG.md).
