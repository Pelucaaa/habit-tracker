# Guía de uso

Tu espacio para el trading, los hábitos y tu día a día. Todo se guarda en tu PC; no hay nube ni cuentas.

## Abrir y cerrar la app

- Haz **doble clic en `abrir.bat`**. Se abre una ventana negra y la app en el navegador (http://localhost:8765).
- **Deja la ventana negra abierta** mientras la usas. Si la cierras, la app deja de guardar.
- Para apagarla, cierra la ventana negra.
- Si se actualiza la app, cierra la ventana negra y vuelve a abrir `abrir.bat`.

## Inicio

- Pantalla partida en dos: **Journal** a la izquierda y **Hábitos** a la derecha. Haz clic en un lado para entrar.
- **Poner foto / Cambiar foto** (abajo de cada mitad): eliges tu foto motivadora.
- La **frase** de arriba se cambia haciendo clic sobre ella.
- Arriba a la derecha tienes la hora de España, Londres y Nueva York. El punto verde indica que ese mercado está abierto (horario aproximado, sin festivos).

## Menú y atajos

- Arriba tienes todos los apartados. "Mi espacio" te lleva al inicio.
- **Lupa o Ctrl+K**: buscador de trades, notas y tareas.
- **Esc**: cierra la ventana que tengas abierta.
- Las **frases de cada cabecera** se cambian haciendo clic sobre ellas.

## Journal

### Resumen
- **Pre-trade**: toca las confluencias que ves. La barra se llena y te da una nota:
  - **A**: 3 o más confluencias. **B**: 2. **C**: 0 o 1.
- **Registrar trade**: abre el formulario con esas confluencias ya marcadas.
- **Hoy no opero**: si decides no operar (mal movimiento, noticias…), eliges el motivo. Cuenta como respetar tus reglas y no rompe la racha. Se puede deshacer.
- **Pausa**: tras varias pérdidas seguidas (2 por defecto) sale una cuenta atrás (20 min) y no puedes registrar desde el pre-trade.
- **Hoy se acabó**: si llegas a tu límite diario (-2R por defecto), el pre-trade se cierra hasta mañana.
- **Cosas a mejorar**: avisos automáticos de tus últimos 30 días (trades C, revenge trading, sesión floja…).

### Registrar un trade
- Fecha, resultado en R, par, dirección, setup y sesión.
- **Confluencias** y **checklist de gestión**: se marcan tocando las tarjetas.
- **Errores**: marca los que cometiste.
- **Captura**: elige un archivo o pégala con **Ctrl+V**.
- Para editar o borrar un trade, haz clic en él en cualquier lista.

### Trades
- Lista completa con filtros por par, setup, sesión, nota y ganadores/perdedores.

### Semana
- Resumen de la semana: trades, acierto, R, disciplina y hábitos.
- Cada día con su R y sus hábitos, tus mejores y peores trades, y si rindes mejor los días que cumples tus hábitos.

### Calendario
- Cada día en **verde** (ganancia) o **rojo** (pérdida) con su R. Los días de "no opero" salen en gris.

### Estadísticas
- Acierto, R total, medias, disciplina, **curva de equity** y desglose por nota, setup, sesión, día, par y confluencia.

### Calculadora
- Para la **regla de consistencia** de las prop firms.
- Pon el % (30, 40, 50…), tu beneficio total y tu mejor día. Te dice si cumples, cuánto beneficio necesitas, cuánto te falta y lo máximo que puedes ganar en un día sin romperla.
- **Rellenar con mis trades**: pon la fecha de inicio de la evaluación y cuánto vale 1R en $.

## Hábitos

- **Día**: marca tus hábitos (sí/no o cantidad, como horas de sueño). Cambia de día con las flechas.
- **Racha** (llama): días seguidos cumpliendo ese hábito.
- **Hábitos automáticos** (etiqueta "auto"): se marcan solos con tu journal. Los días que no operas no cuentan.
- **Notas del día**: lo que quieras recordar.
- **Calendario**: el % de hábitos de cada día, tus notas, tu R, tus **tareas** y la **fecha límite de tus objetivos**. Haz clic en un día para verlo y editarlo; desde ahí también puedes marcar las tareas de ese día.
- **Análisis**: hábitos flojos, hábitos fuertes y cómo afectan a tu trading.

## Tareas

- Dos listas: **Hoy** y **Esta semana**. Escribe y pulsa **Enter**.
- Lo que no termines hoy aparece mañana como pendiente.
- En la lista de **Hoy** puedes cambiar la fecha para planificar otro día. Esas tareas salen en **Próximos días** y en el calendario de Hábitos.

## Objetivos

- Crea un objetivo con su meta (por ejemplo, 3000 $ o 12 libros) y una fecha límite opcional.
- Cambia el número para actualizar el progreso. Al llegar al 100% la tarjeta se pone en negro.
- Si tiene fecha límite, aparece ese día en el calendario de Hábitos.

## Finanzas

- Apunta ingresos, gastos y trading (en Trading, un gasto va en negativo: por ejemplo -150 por una evaluación).
- Verás el balance del mes, el del año y los gastos por categoría. Cambia de mes con las flechas.

## Notas

- Fondo negro, estilo móvil. **+** para crear una nota. La primera línea es el título. Se guarda sola.

## Muro

- Tu tablero de inspiración: **Imagen**, **Texto** grande o **Nota** con chincheta.
- **Arrastra** para mover, **doble clic** para escribir y la **esquina inferior derecha** para cambiar el tamaño.

## Reloj

- La hora en grande sobre negro. **Pantalla completa** arriba a la derecha.
- **Temporizador de foco**: 25, 50 o 90 minutos. Suena al terminar.
- **Cronómetro**: cuenta hacia arriba, con pausa y reinicio.

## Configuración (icono de ajustes, arriba a la derecha)

- Listas de **pares, setups, sesiones, confluencias, checklist de gestión y errores**: añade o quita lo que quieras.
- **Hábitos**: nombre y tipo (Sí/No, Cantidad o Automático).
- **Reglas de riesgo**: límite diario en R, pérdidas seguidas para la pausa y minutos de pausa.
- **Frases** de cada apartado.
- **Fotos del inicio**.
- **Copia de seguridad** (ver abajo).

## Copias de seguridad

- Cada semana se hace **una copia automática** (datos + fotos) en un archivo .zip. Se guardan las **últimas 8**.
- Por defecto van a la carpeta `copias` dentro de la app. **Recomendado**: en Configuración pon una carpeta de Google Drive o un USB (por ejemplo `G:\Mi unidad\Copias journal`).
- **Hacer copia ahora**: copia inmediata.
- **Restaurar**: cierra la app, descomprime el .zip y copia `datos.db` y la carpeta `imagenes` dentro de la carpeta de la app, sustituyendo las que hay.

## Dónde están tus datos

- `datos.db`: todos tus datos.
- `imagenes`: capturas y fotos.
- No borres esos dos ni los muevas de la carpeta de la app.
