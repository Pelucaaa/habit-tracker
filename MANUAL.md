# Guía de uso

Tu espacio para el trading, los hábitos y tu día a día. Todo se guarda en tu PC; no hay nube ni cuentas.

## Abrir y cerrar la app

- Haz **doble clic en `abrir.vbs`**. La app se abre en el navegador (http://localhost:8790) sin ventana negra.
- Consejo: clic derecho en `abrir.vbs` → **Enviar a → Escritorio (crear acceso directo)**, y lo tienes siempre a mano.
- Si ya estaba abierta, solo se abre otra pestaña. Si otro programa usa el puerto 8790, te sale un aviso. Cerrar la pestaña **no** apaga la app.
- Para apagarla: **Configuración → Móvil → Cerrar la app**.
- Cuando se actualiza la app, se **reinicia sola** en unos segundos (no hace falta cerrarla y abrirla). Si solo cambia lo visual, basta con F5.
- Si algo falla, abre `abrir.bat`: es lo mismo pero con la ventana negra, que enseña el error.
- Si se actualiza la app, ciérrala desde Configuración y vuelve a abrir `abrir.vbs`.

## Inicio

- Pantalla partida en dos: **Journal** a la izquierda y **Hábitos** a la derecha. Haz clic en un lado para entrar.
- **Poner foto / Cambiar foto** (abajo de cada mitad): eliges tu foto motivadora.
- Arriba a la izquierda, el saludo, la fecha y tu **frase** (se cambia haciendo clic sobre ella).
- Arriba a la derecha tienes la hora de España, Londres y Nueva York. El punto verde indica que ese mercado está abierto (horario aproximado, sin festivos).

## Menú y atajos

- **Fechas**: al tocar un campo de fecha se abre un calendario. "Hoy" pone el día de hoy; en los trades también eliges la hora.
- Arriba tienes todos los apartados. "Mi espacio" te lleva al inicio.
- **Lupa o Ctrl+K**: buscador de trades, notas y tareas.
- **Esc**: cierra la ventana que tengas abierta.
- Las **frases de cada cabecera** se cambian haciendo clic sobre ellas.

## Journal

### Resumen
- **Plan del día** (arriba): antes de abrir, apunta bias, noticias, DOL, key levels y condiciones. Se guarda y queda resumido; con **Editar** lo cambias. Si marcas **FOMC**, el día pasa a "no opero". Con "Sin bias claro" te recuerda que lo normal es no operar.
- **Franja de la sesión** (dentro del pre-trade): te dice si la sesión NY AM está cerrada, cuándo abre, cuánto falta para el próximo open (9:30, 9:45, 10:00, 10:15 NY) y qué modelo toca. Avisa de los minutos justo antes de un open, de la hora de la noticia, de FOMC/festivos y de que a partir de las 10:30 NY ya es tarde. Todo en tu hora.
- **Pre-trade**: toca las confluencias que ves. La barra se llena y te da una nota:
  - **C**: falta alguna **obligatoria** (te dice cuáles). No entres.
  - **B**: todas las obligatorias.
  - **A**: todas las obligatorias y al menos una **extra** (SMT, sponsorship, liquidez en el TP).
  - Las obligatorias/extra se eligen en Configuración. Si no marcas ninguna obligatoria, vuelve la regla antigua (A: 3+, B: 2, C: 0-1).
- **Registrar trade**: abre el formulario con esas confluencias ya marcadas.
- **Hoy no opero**: si decides no operar (mal movimiento, noticias…), eliges el motivo. Cuenta como respetar tus reglas y no rompe la racha. Se puede deshacer.
- **Pausa**: tras varias pérdidas seguidas (2 por defecto) sale una cuenta atrás (20 min) y no puedes registrar desde el pre-trade.
- **Hoy se acabó**: si llegas a tu límite diario (-2R por defecto), el pre-trade se cierra hasta mañana.
- **Hoy ya está**: al llegar al máximo de trades del día (2 por defecto) también se cierra.
- **Cosas a mejorar**: avisos automáticos de tus últimos 30 días (trades C, revenge trading, sesión floja…).

### Registrar un trade
- Fecha, resultado en R, par, dirección, **modelo de entrada** (Judas Swing, Continuación, Mech Model, Reversión de las 10…) y sesión.
- La nota del trade se guarda al registrarlo.
- **Confluencias** y **checklist de gestión**: se marcan tocando las tarjetas.
- **Errores**: marca los que cometiste.
- **Captura**: elige un archivo o pégala con **Ctrl+V**.
- Para editar o borrar un trade, haz clic en él en cualquier lista.

### Trades
- Lista completa con filtros de un toque: Ganadores, Perdedores, Break-even, +1R o más, +2R o más, -1R o peor; y por fecha: Hoy, Esta semana, Este mes, Últimos 30 días.
- Desplegables por par, setup, sesión, nota y dirección (largo/corto), y la casilla **Con errores**.
- Arriba ves cuántos trades salen, el total en R, el acierto y la media. **Quitar filtros** lo deja todo como al principio.

### Semana
- Resumen de la semana: trades, acierto, R, disciplina y hábitos.
- Cada día con su R y su % de hábitos, tus mejores y peores trades, y si rindes mejor los días que cumples tus hábitos.

### Calendario
- Cada día en **verde** (ganancia) o **rojo** (pérdida) con su R. Los días de "no opero" salen en gris.
- Toca un día para ver **solo lo de ese día**: sus trades (toca uno para abrirlo), errores, descripción, el plan del día y si no operaste.
- Si el trade tiene captura, sale en pequeño: tócala y se abre en grande. Toca fuera, la × o Esc para cerrarla. En el formulario del trade también puedes tocar la captura para verla en grande.

### Modelo
- Arriba eliges el modelo: **Mi entrada A+** (FVG alto + barrida + IFVG en 1m/5m → DOL), los 4 del bootcamp (**Judas Swing**, **Continuación**, **Mech Model**, **Reversión de las 10**) y el concepto **Equilibrium** (premium y discount).
- Cada uno tiene lo mismo: mapa, gráfico, pasos y ejemplos propios.
- **Mapa mental** con 6 piezas (hora, contexto, stop, gatillo, objetivo…) y la franja **No entro si…**.
- **Cómo se ve**: un gráfico de ejemplo con velas, en **Largo** o **Corto**, con el rango, la barrida, el FVG, la IFVG, la entrada, el stop y el DOL.
- **Paso a paso** en 5 pasos.
- **Ejemplos**: capturas de entradas ganadoras con sus confluencias. Toca la foto para verla en grande. **+ Añadir ejemplo** para subir otra al modelo que tengas abierto (captura, título, dirección, confluencias y qué pasó). **Quitar** la borra de la lista.

### Estadísticas
- Acierto, R total, medias, disciplina, **curva de equity** y desglose por nota, modelo, sesión, día, par, confluencia y **open de 15 min** (9:30, 9:45, 10:00, 10:15 NY), para ver en cuál rindes mejor.

### Calculadora
- Para la **regla de consistencia** de las prop firms.
- Pon el % (30, 40, 50…), tu beneficio total y tu mejor día. Te dice si cumples, cuánto beneficio necesitas, cuánto te falta y lo máximo que puedes ganar en un día sin romperla.
- **Rellenar con mis trades**: pon la fecha de inicio de la evaluación y cuánto vale 1R en $.

## Hábitos

- **Día**: marca tus hábitos (sí/no o cantidad, como horas de sueño). Cambia de día con las flechas.
- **Racha** (llama): días seguidos cumpliendo ese hábito.
- **Hábitos semanales** (como Ejercicio, 4 días/semana): en Configuración → Hábitos, al lado de "Sí / No", eliges cuántos días a la semana. Los días de descanso **no cuentan como fallo**: solo suman los días que lo haces (si vas 5, cuenta igual). Al lado ves "2/4 esta semana", la racha va en **semanas** cumpliendo la meta, y el aviso salta si la semana pasada no llegaste.
- **Solo L-V**: en Configuración → Hábitos marca "Solo L-V" en los hábitos que no se hacen el finde (preparar el plan, seguir el plan de trading…). Sábado y domingo no salen, no cuentan ni rompen la racha, y el bot tampoco los pide. Los de trading ya vienen marcados.
- **Hábitos automáticos** (etiqueta "auto"): se marcan solos con tu journal (por ejemplo "Hice el plan del día antes de operar"). Los días que no operas no cuentan.
- **Tareas del día**: al lado de los hábitos, en tarjetas y con cuántas llevas hechas. Debajo, las de **Esta semana** y el objetivo que acabe ese día.
- **Nota del día**: un apunte corto de cómo fue el día o algo a recordar. Sale en el Calendario. La caja es pequeña y crece al escribir.
- **Hábitos de la semana** (debajo del día): cada hábito con sus 7 días de la semana que estás viendo.
- **Análisis**: hábitos flojos, hábitos fuertes y cómo afectan a tu trading.
- Los hábitos con aviso del análisis llevan un **puntito** al lado del nombre (rojo si va flojo, verde si va fuerte). Pasa el ratón o tócalo para leer el aviso.

## Tareas

- Dos listas: **Hoy** y **Esta semana**. Escribe y pulsa **Enter**.
- Lo que no termines hoy aparece mañana como pendiente.
- En la lista de **Hoy** puedes cambiar la fecha para planificar otro día. Esas tareas salen en **Próximos días** y en el **Calendario**.

- **Aviso de tareas sin hacer**: desde las **22:00**, si te queda alguna tarea de hoy, al abrir la app sale un aviso con **!**. También salen las de días pasados que siguen pendientes y, el domingo por la noche, las de la semana.
  - **Hecha**: la marca como hecha.
  - **No la hice**: queda apuntada como **no hecha** (en rojo, con ⚠) en su día del Calendario y deja de pasar a los días siguientes. Si luego la haces, márcala y se quita lo rojo.
  - **Luego**: el aviso vuelve a salir en una hora.

## Calendario

- Apartado propio en el menú. Lo del trading no sale aquí: está en el calendario del Journal.
- Cada día muestra:
  - Los **hábitos** con barra y número (ej. **3/6** = 3 de 6 hechos).
  - Tus **tareas** con fecha se añaden solas a su día (las hechas, tachadas; las no hechas, en rojo). Si hay más de 2, sale "+N tareas más".
  - Las tareas de **Esta semana** salen en una franja encima de su semana, con cuántas llevas.
  - **Acaba: …** el día de la fecha límite de un objetivo.
  - Tu nota del día.
- En el móvil, por espacio, se ve la barra con el número de hábitos, la primera tarea pendiente (resaltada, con "+N" si hay más) y un icono si hay objetivo o nota.
- Toca un día para ir a Hábitos de ese día: marcar hábitos, escribir la nota o hacer sus tareas.

## Objetivos

- Al crear un objetivo eliges el tipo:
  - **Cantidad**: una meta con número (3000 $, 12 libros). Cambia el número de lo que llevas o escribe en **+ sumar** lo nuevo y pulsa Enter.
  - **Progresivo**: escalones que vas subiendo (100, 500, 1000 € o 60, 70, 80 kg), separados por comas. Se ven como una **escalera**: el peldaño en el que estás se va llenando y, al llegar, se ilumina, sale un poco de **confeti** y se apunta la fecha. El % es hacia el escalón que toca. Para decimales usa punto (82.5).
  - **Pasos**: una lista de pasos (crear la oferta, contactar, cerrar…), uno por línea. Al marcarlos, el % sube solo. Puedes añadir o quitar pasos en la tarjeta.
- Fecha límite opcional: aparece ese día en el **Calendario**.
- **Editar**: el lápiz de cada tarjeta. Puedes cambiar el título, la meta, los pasos, los escalones, la fecha o incluso el tipo. Lo que llevas se conserva: los pasos que no cambias siguen marcados y los escalones ya logrados mantienen su fecha.
- Al llegar al 100% la tarjeta cambia de color.

## Finanzas

- Apunta **ingresos** y **gastos** (fecha, concepto, categoría y cantidad).
- Verás el balance del mes, el del año y los gastos por categoría. Cambia de mes con las flechas.
- **Calendario** (abajo): cada día en verde o rojo con su balance. Toca un día para ver solo sus movimientos y apuntar en esa fecha; "Ver todo el mes" lo quita.

## Notas

- Fondo negro, estilo móvil. **+** para crear una nota. La primera línea es el título. Se guarda sola.
- Ya tienes una nota con el **resumen de la estrategia del bootcamp** (horario, modelos, checklist, gestión). Puedes editarla.
- **Papelera** (icono de papelera arriba, al lado del +): las notas que borras van ahí. Puedes **Restaurar** o **Eliminar** para siempre. Se borran solas a los **15 días**.

## Muro

- Tu tablero de inspiración: **Imagen**, **Texto** grande o **Nota** con chincheta.
- **Arrastra** para mover, **doble clic** para escribir y la **esquina inferior derecha** para cambiar el tamaño.
- En el móvil el muro se ve entero, a escala, igual que en el PC.
- **Girar**: arrastra el botón redondo de arriba a la izquierda (sale al pasar el ratón). Doble clic en él lo deja recto.
- En las fotos, doble clic encima para escribir un pie de foto.

## Reloj

- La hora en grande sobre negro. **Pantalla completa** arriba a la derecha.
- **Temporizador de foco**: 25, 50 o 90 minutos. Suena al terminar.
- Hace un sonido suave al empezar (sube) y al parar o pausar (baja), tanto en el temporizador como en el cronómetro.
- **Cronómetro**: cuenta hacia arriba, con pausa y reinicio. Al abrirlo se pone en grande en el centro y la hora pasa a pequeña arriba.

## Configuración (icono de ajustes, arriba a la derecha)

- Listas de **pares, modelos, sesiones, confluencias, checklist de gestión y errores**: añade o quita lo que quieras.
- En las confluencias, pulsa **obligatoria/extra** para cambiar el tipo.
- **Hábitos**: nombre y tipo (Sí/No, Cantidad o Automático).
- **Reglas de riesgo**: límite diario en R, pérdidas seguidas para la pausa, minutos de pausa y máximo de trades al día.
- **Frases** de cada apartado.
- **Fotos del inicio**.
- **Móvil**: la dirección para el móvil y el botón **Cerrar la app**.
- **Copia de seguridad** (ver abajo).

### Telegram (Mayordomo)
- Tu bot **Mayordomo** te escribe tus tareas y avisos, y le puedes escribir para apuntar cosas. Lo que apuntes sale en la app al momento (en el móvil, al sincronizar).
- Escríbele **/menu** para ver todo. También tienes las órdenes en el botón **/** de Telegram. Puedes escribir con o sin barra, en normal:
  - **Tareas**: `tarea comprar pan` (hoy), `tarea mañana llamar`, `añade tarea 15 de diciembre cita`, `tarea el viernes …`, `tarea semana grabar vídeo`. `hecha comprar pan` la marca.
  - **Hábitos**: `hecho lectura`, `dormí 7 horas`, `hecho 2` (por número) o `/hecho` solo para marcarlos con botones. En los de cantidad (como Dormir) te pregunta cuánto con botones. `racha` te dice tus rachas.
  - Si tocas una orden del menú **/** sin escribir nada más (por ejemplo `/trade`), te dice en una línea cómo escribirla.
  - **Trading**: `trade nq +1.5`, `trade es -1 corto` (añade A, B o C si quieres). Se guarda con la hora y te avisa si toca pausa o límite. Complétalo luego en la app. `no opero noticias` marca el día sin operar.
  - **Dinero**: `gasto 12 cena`, `ingreso 300 cliente`.
  - **Recordatorios**: `recuérdame 18:00 llamar`, `recuérdame en 30 min …`, `recuérdame mañana 10:00 …`.
  - **Nota del día**: `nota dormí mal`.
  - **Copia de seguridad**: `copia` (o el botón del menú). Se guarda donde siempre, en la carpeta de copias que tengas en Configuración.
  - **Consultas**: `hoy`, `resumen`, `semana`, `objetivos`.
  - **Ver un día**: `dia 7 de diciembre`, `dia 7/12`, `ayer`, `qué pasó el lunes` o el botón **📅 Ver un día** del menú. Te enseña todo lo de ese día: trades (hora, par, R, nota y errores), plan, hábitos, tareas, nota del día y dinero.
- **Mensajes con tus tareas** (por defecto): lunes a viernes a las 20:00 y sábado y domingo a las 19:00, un resumen de hoy (tareas, semanales y hábitos con ✅ y ⬜) y lo de mañana. Sábado y domingo a las 9:00, las tareas del día. Cambia días, horas y tipo en Configuración → Telegram. **Enviar prueba** te manda uno al momento.
- **Avisos** (se activan o quitan en Configuración → Telegram):
  - **Aperturas**: Londres (10 min antes) y NY AM (15 min antes, para el análisis; te recuerda si no has hecho el plan). No llegan si marcaste "Hoy no opero" o si hay FOMC o bank holiday.
  - **Riesgo**: pausa tras pérdidas seguidas, límite diario y máximo de trades, con lo que apuntes en la app o en el bot.
  - **Objetivos**: 7, 3 y 1 día antes de la fecha límite, y el mismo día.
  - **Resumen de la semana**: domingo a las 20:30 (trading, hábitos, tareas y dinero).
- Los mensajes los manda el PC: solo llegan si está **encendido con la app abierta**. Si lo enciendes tarde, te llega el del día (hasta 4 h tarde), no los atrasados.
- Para conectarlo, escríbele cualquier cosa al bot. El token se guarda solo en tu PC, en **telegram.json** (no se sube a GitHub).

## Móvil (Android)

Usas la misma app en el móvil. Los datos no salen de tu casa: se pasan directamente entre el PC y el móvil por tu wifi.

**Si el PC cambia de dirección** (el router a veces le da otra IP): el móvil lo busca solo en la wifi y sigue pasando los datos. En Configuración → Móvil te avisa de la nueva dirección; ábrela en Chrome y cámbiala también en el flag para tener las últimas mejoras. Para que no cambie nunca, en el router puedes "reservar" la IP del PC (DHCP estático).

**Cómo funciona**
- Con el PC encendido, la app abierta y el móvil en la misma wifi, todo se sincroniza solo (cada 30 segundos y al abrirla).
- Fuera de casa la app también funciona: lo que hagas se guarda en el móvil y se pasa al PC al volver a la wifi.
- Si cambias lo mismo en los dos sitios, gana el cambio más reciente.
- Arriba sale "Sin conexión con el PC" cuando no llega al PC, con los cambios que faltan por subir.
- Las fotos y capturas nuevas solo se pueden subir estando en casa (las que ya tienes se ven sin conexión si ya las abriste antes en el móvil).

**Conectarlo la primera vez**
1. En el PC, abre la app. La primera vez Windows puede preguntar por el firewall: marca **Redes privadas** y pulsa **Permitir**.
2. En el PC, ve a **Configuración → Móvil** y apunta la dirección (algo como `http://192.168.1.35:8790`).
3. En el móvil, abre **Chrome** y escribe `chrome://flags`. Busca **Insecure origins treated as secure**, pega la dirección, ponlo en **Enabled** y pulsa **Relaunch**. Sin este paso funciona, pero solo en casa.
4. Abre esa dirección en Chrome. Menú ⋮ → **Instalar app** (o "Añadir a pantalla de inicio").
5. Listo: ábrela desde el icono "Mi espacio".

**Si un día no conecta**
- Comprueba que la app está abierta en el PC y que los dos estáis en la misma wifi.
- Si la dirección de Configuración → Móvil ha cambiado, repite los pasos 3 y 4 con la nueva. Para que no cambie, en el router puedes reservar la IP del PC (opcional).

## Copias de seguridad

- Cada semana se hace **una copia automática** (datos + fotos) en un archivo .zip. Se guardan las **últimas 8**.
- Por defecto van a la carpeta `copias` dentro de la app. **Recomendado**: en Configuración pon una carpeta de Google Drive o un USB (por ejemplo `G:\Mi unidad\Copias journal`).
- **Hacer copia ahora**: copia inmediata.
- Las copias incluyen también lo que hayas hecho en el móvil (cuando ya se ha sincronizado).
- **Restaurar**: cierra la app, descomprime el .zip y copia `datos.db` y la carpeta `imagenes` dentro de la carpeta de la app, sustituyendo las que hay.

## Dónde están tus datos

- `datos.db`: todos tus datos.
- `imagenes`: capturas y fotos.
- No borres esos dos ni los muevas de la carpeta de la app.
