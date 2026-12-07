# Cómo instalar Kindred

[English](INSTALL.md) · **Español** · [Français](INSTALL.fr.md)

Esta guía te acompaña paso a paso. No necesitas saber nada de programación. Calcula
unos 30 minutos, casi todo esperando a que terminen las descargas.

> **El instalador está en inglés,** igual que LM Studio, el programa que hace funcionar
> la IA. En esta guía verás sus mensajes tal como aparecen, en inglés, con su
> traducción. Kindred en sí puede funcionar en español.

**Windows:**

- [Antes de empezar](#antes-de-empezar)
- [Instalar: la forma fácil](#instalar-la-forma-fácil)
- [Instalar desde una descarga](#instalar-desde-una-descarga)
- [Qué hace el instalador](#qué-hace-el-instalador)
- [Abrir Kindred](#abrir-kindred)
- [Actualizar](#actualizar)
- [Desinstalar](#desinstalar)
- [Solución de problemas](#solución-de-problemas)

**Mac y Linux:** [todo en una sección](#mac-y-linux)

**Cualquier sistema:** [usar Kindred en tu teléfono](#usar-kindred-en-tu-teléfono) · [instalar a mano](#instalar-a-mano)

## Antes de empezar

**Tu computadora necesita:**

| | Mínimo | Recomendado |
| --- | --- | --- |
| Sistema | Windows 10 u 11, de 64 bits | Windows 11 |
| Memoria (RAM) | 8 GB | 16 GB |
| Tarjeta gráfica | ninguna: funciona con el procesador, pero despacio | NVIDIA, AMD o Intel con 6 GB de memoria de vídeo o más |
| Espacio libre en disco | 10 GB | 15 GB |
| Otros | un micrófono y conexión a internet para instalar | auriculares |

**¿No sabes qué tiene tu computadora?** Pulsa `Ctrl` + `Shift` (`Mayús`) + `Esc` para
abrir el **Administrador de tareas** y haz clic en **Rendimiento**. **Memoria** muestra
tu RAM. **GPU** muestra tu tarjeta gráfica; su "Memoria de GPU dedicada" es la memoria
de vídeo. El instalador también lo comprueba todo y te avisa si falta algo.

**Sobre la tarjeta gráfica.** El modelo de IA de Kindred funciona en tu propia
computadora. Con una tarjeta gráfica de 6 GB de memoria de vídeo o más, las respuestas
empiezan en uno o dos segundos. Sin ella también funciona, pero cada respuesta puede
tardar de 10 a 30 segundos.

**No necesitas permisos de administrador.** Todo se instala solo para tu usuario de
Windows.

## Instalar: la forma fácil

1. Abre el menú **Inicio**, escribe `PowerShell` y abre **Windows PowerShell**. Se abre
   una ventana con fondo azul o negro.
2. Copia esta línea, pégala en esa ventana (con clic derecho se pega) y pulsa `Enter`:

   ```powershell
   irm https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.ps1 | iex
   ```

3. El instalador revisa tu computadora y te muestra su plan. Pulsa `Enter` para
   continuar.
4. Espera. El modelo de IA ocupa unos 6 GB, así que esta parte puede tardar con una
   conexión lenta. Si LM Studio abre una ventana durante la instalación, puedes saltarte
   sus pantallas de bienvenida y dejarla abierta.
5. Cuando diga **Kindred is installed** ("Kindred está instalado"), pulsa `Enter` para
   abrirlo.

Kindred se instala en `%LOCALAPPDATA%\Kindred` (por ejemplo,
`C:\Users\tú\AppData\Local\Kindred`). Se añade un icono de **Kindred** a tu escritorio
y al menú Inicio.

> **¿Es seguro pegar un comando así?** Es buena pregunta. Esa línea descarga
> [install.ps1](install.ps1) de este proyecto y lo ejecuta. Puedes leer el script antes:
> es texto normal, con comentarios (en inglés). Si prefieres no ejecutarlo directamente
> desde internet, usa el método siguiente.

## Instalar desde una descarga

1. Descarga [kindred.zip](https://github.com/MrSharpBones/kindred/releases/latest/download/kindred.zip). Es la última versión publicada; la
   [página de versiones](https://github.com/MrSharpBones/kindred/releases/latest) cuenta qué hay de nuevo (en inglés).
2. Busca el ZIP en tu carpeta de Descargas. Haz clic derecho sobre él y elige
   **Extraer todo…**. Elige un lugar donde vayas a guardarlo, por ejemplo tu carpeta
   Documentos.
3. Abre la carpeta extraída y haz doble clic en **Install Kindred.bat**.
4. Si Windows muestra **"Windows protegió tu PC"**, haz clic en **Más información** y
   luego en **Ejecutar de todas formas**. Windows muestra este aviso con cualquier
   script descargado de internet que no venga de una gran empresa.
5. Sigue los pasos 3 a 5 de [la forma fácil](#instalar-la-forma-fácil).

Si usas git, también puedes hacer
`git clone https://github.com/MrSharpBones/kindred.git` y ejecutar
**Install Kindred.bat** en la copia.

No muevas la carpeta después de instalar. Si la mueves, vuelve a ejecutar
**Install Kindred.bat** para que los accesos directos apunten al nuevo lugar.

## Qué hace el instalador

El instalador explica su plan y pregunta una vez antes de cambiar nada. Cada paso se
salta si ya está hecho, así que puedes volver a ejecutarlo cuando quieras para reparar
una instalación.

1. **Revisa tu computadora:** versión de Windows, memoria, tarjeta gráfica y espacio en
   disco.
2. **Python 3.12**, el lenguaje en el que está escrito Kindred. Si no tienes Python
   3.11, 3.12 o 3.13, el instalador instala la 3.12 con
   [winget](https://learn.microsoft.com/windows/package-manager/winget/), el instalador
   de aplicaciones del propio Windows.
3. **Un entorno de Python privado.** Los paquetes de Kindred van en una carpeta `.venv`
   dentro de la carpeta de Kindred, así que no afectan a nada más de tu computadora.
4. **[LM Studio](https://lmstudio.ai)**, el programa gratuito que hace funcionar el
   modelo de IA. Se instala con winget si no lo tienes.
5. **El modelo de IA**, [Gemma 4 E4B](https://huggingface.co/google/gemma-4-e4b), de
   unos 6 GB, descargado a través de LM Studio.
6. **El modelo de reconocimiento de voz**, Whisper "small", de unos 0,5 GB. Convierte tu
   voz en texto en tu computadora.
7. **Accesos directos** en tu escritorio y en el menú Inicio.

Instalar Python y LM Studio con winget significa aceptar sus condiciones de licencia; el
instalador te lo dice antes de continuar.

**Opciones de Install Kindred.bat.** Puedes añadirlas al ejecutarlo desde una ventana de
comandos, por ejemplo `"Install Kindred.bat" -DryRun`. Con la línea de PowerShell, usa
esta forma:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.ps1))) -DryRun
```

Las opciones son:

| Opción | Qué hace |
| --- | --- |
| `-DryRun` | Revisa tu computadora y muestra el plan, sin cambiar nada |
| `-Yes` | No pregunta antes de continuar |
| `-SkipModels` | No descarga ahora los modelos de IA y de voz |
| `-NoShortcuts` | No crea accesos directos |
| `-Headless` | Instala el servicio en segundo plano de LM Studio (llmster) en lugar de la aplicación LM Studio. Úsala si nunca quieres ver la ventana de LM Studio. |
| `-NoLaunch` | No ofrece abrir Kindred al final |

## Abrir Kindred

Haz doble clic en el icono de **Kindred** de tu escritorio, o búscalo en el menú Inicio.

1. Se abre una ventana negra. Es el motor de Kindred. **Déjala abierta mientras hablas;
   si la cierras, se cierra Kindred.** Puedes minimizarla.
2. La aplicación se abre en su propia ventana. La primera vez tarda un minuto más o
   menos en cargar el modelo.
3. Si tu computadora está en español, la aplicación se abre en español. Si no, en
   **Your language** ("tu idioma"), elige **Español** y la aplicación pasa al español.
   Si practicas inglés o francés, verás las correcciones y explicaciones en español.
4. Elige el idioma que quieres practicar, alguien con quien hablar, tu nivel y un tema,
   y pulsa **Empezar**.
5. Permite el micrófono cuando el navegador lo pida.
6. Habla. Cuando haces una pausa, te responden.

**Consejos:**

- **Usa auriculares** si puedes. Si no, el micrófono puede oír la voz que sale de tus
  altavoces.
- Si te responden antes de que termines, pon un valor más largo en **Pausa para
  responder**.
- Puedes escribir en vez de hablar, abajo en la conversación.
- Haz clic en cualquier palabra o frase que digan para ver la traducción.
- También puedes hablar desde tu teléfono: consulta [Usar Kindred en tu teléfono](#usar-kindred-en-tu-teléfono).

## Actualizar

- **Si usaste la forma fácil:** vuelve a ejecutar la misma línea de PowerShell.
  Descarga la última versión de Kindred encima de la anterior. Tus conversaciones,
  recuerdos y ajustes se conservan.
- **Si descargaste el ZIP:** descarga y extrae el ZIP nuevo. Copia tus carpetas
  `memories` y `sessions` (y `config.json`, si creaste uno) de la carpeta antigua a la
  nueva. Luego ejecuta **Install Kindred.bat** en la carpeta nueva.
- **Si usaste git:** ejecuta `git pull` y luego **Install Kindred.bat**.

## Desinstalar

Haz doble clic en **Uninstall Kindred.bat** en la carpeta de Kindred, o elige
**Uninstall Kindred** en la carpeta Kindred del menú Inicio.

1. Quita los accesos directos y el entorno de Python de Kindred.
2. Pregunta antes de borrar tus conversaciones, recuerdos y ajustes.
3. Pregunta antes de borrar el modelo de reconocimiento de voz.

Deja Python, LM Studio y el modelo de IA donde están, porque otros programas pueden
usarlos. Para quitarlos:

- **El modelo de IA:** en LM Studio, abre **My Models** ("mis modelos") y borra
  `google/gemma-4-e4b`.
- **LM Studio y Python:** en Windows, abre **Configuración > Aplicaciones >
  Aplicaciones instaladas** y desinstálalos.

## Solución de problemas

El instalador escribe sus mensajes en inglés. Aquí están los más comunes, con lo que
significan.

**"winget isn't available."** ("winget no está disponible"). winget viene con Windows 11
y con las versiones recientes de Windows 10, como **Instalador de aplicación**. Instala
o actualiza el
[Instalador de aplicación desde Microsoft Store](https://apps.microsoft.com/detail/9nblggh4nns1)
y vuelve a ejecutar el instalador. O instala tú mismo
[Python 3.12](https://www.python.org/downloads/) y [LM Studio](https://lmstudio.ai); el
instalador usará esos.

**"Python was installed but can't be found yet."** ("Python se instaló, pero todavía no
se encuentra"). Cierra la ventana de PowerShell, abre una nueva y vuelve a ejecutar el
instalador.

**"LM Studio's 'lms' tool isn't set up yet."** ("la herramienta 'lms' de LM Studio aún
no está configurada"). Abre LM Studio. Si lo pide, termina sus pantallas de bienvenida.
Luego vuelve a ejecutar el instalador. Si sigue diciéndolo, en LM Studio abre
**Settings > Developer** ("Ajustes > Desarrollador") y elige instalar la herramienta de
línea de comandos **lms**.

**La descarga del modelo se detuvo.** Vuelve a ejecutar el instalador; continúa donde se
quedó. También puedes descargarlo tú en LM Studio: abre **Discover** ("descubrir"),
busca `gemma-4-e4b` y descarga **google/gemma-4-e4b**.

**La ventana de Kindred dice que el modelo no está listo, o las respuestas son muy
lentas.**

- Asegúrate de que nada más esté usando mucho la tarjeta gráfica, como un juego.
- En LM Studio, comprueba que **google/gemma-4-e4b** está descargado.
- En una computadora sin una tarjeta gráfica adecuada, es normal que las respuestas
  sean lentas.
- Con una tarjeta gráfica de menos de 6 GB, prueba un contexto más pequeño: crea
  `config.json` (consulta [Configuration](README.md#configuration), en inglés) y pon
  `context_length` en `8192`.

**No me oye.** Pulsa **Probar mi micrófono** en la pantalla de inicio: te dice qué pasa
con palabras sencillas. Si eso no lo resuelve:

- Comprueba que el navegador tiene permiso para usar el micrófono: haz clic en el icono
  a la izquierda de la barra de direcciones.
- Elige el micrófono correcto en **Micrófono**, abajo en la aplicación.
- En Windows, abre **Configuración > Privacidad y seguridad > Micrófono** y asegúrate de
  que las aplicaciones pueden usarlo.

**No hay voz.** Las voces vienen del servicio de voz en línea de Microsoft, así que
necesitan conexión a internet. Comprueba que estás conectado.

**"Windows protegió tu PC".** Haz clic en **Más información** y luego en **Ejecutar de
todas formas**. Consulta [Instalar desde una descarga](#instalar-desde-una-descarga).

**PowerShell dice que la ejecución de scripts está deshabilitada.** Usa
**Install Kindred.bat** en su lugar; deja que el instalador se ejecute sin cambiar la
configuración de tu sistema.

**Otra cosa.** Vuelve a ejecutar el instalador con `-DryRun` y mira lo que dice. Kindred
también guarda información de diagnóstico en la carpeta `logs`. Si no sabes cómo
seguir, [abre un issue](https://github.com/MrSharpBones/kindred/issues) y cuenta lo que
ves; puedes escribir en español. No incluyas nada personal de tus conversaciones.

## Mac y Linux

### Qué necesitas

| | Mínimo | Recomendado |
| --- | --- | --- |
| Mac | cualquier Mac con macOS 11 o posterior | un Mac con Apple Silicon (M1 o posterior) y 16 GB de memoria |
| Linux | 64 bits, Intel/AMD o ARM; Ubuntu, Debian, Fedora, Arch y similares | una tarjeta gráfica NVIDIA o AMD con 6 GB de memoria de vídeo o más |
| Memoria (RAM) | 8 GB | 16 GB |
| Espacio libre en disco | 10 GB | 15 GB |
| Otros | un micrófono, conexión a internet para instalar, y Chrome, Edge, Chromium o Brave | auriculares |

**En un Mac,** Apple Silicon (M1, M2, M3 o posterior) hace funcionar bien el modelo,
porque el procesador y la parte gráfica comparten la memoria. Para saber cuál tienes,
abre el menú Apple y elige **Acerca de este Mac**: dice **Chip: Apple M…** o
**Procesador: Intel…**. Los Mac con Intel funcionan, pero cada respuesta puede tardar de
10 a 30 segundos.

**En Linux,** una tarjeta gráfica NVIDIA funciona mejor. Asegúrate de que su
controlador está instalado (`nvidia-smi` debería mostrar tu tarjeta). Las tarjetas AMD
funcionan con Vulkan. Sin tarjeta gráfica, funciona con el procesador, despacio.

**No necesitas contraseña de administrador,** con una excepción: en Linux, LM Studio
necesita una biblioteca del sistema llamada libatomic. La mayoría de los sistemas ya la
tienen. Si el tuyo no, el instalador te lo dice y te pregunta antes de instalarla, lo
que pide tu contraseña.

### Instalar

1. Abre **Terminal**. En un Mac, pulsa `Cmd` + `Espacio`, escribe `Terminal` y pulsa
   `Return`. En Linux, está en el menú de aplicaciones, o pulsa `Ctrl` + `Alt` + `T` en
   la mayoría de los sistemas.
2. Copia esta línea, pégala en Terminal y pulsa `Return`:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.sh | bash
   ```

3. El instalador revisa tu computadora y te muestra su plan. Pulsa `Return` para
   continuar.
4. Espera mientras lo descarga todo; el modelo de IA ocupa unos 6 GB.
5. Cuando diga **Kindred is installed** ("Kindred está instalado"), pulsa `Return` para
   abrirlo.

Kindred se instala en `~/Library/Application Support/Kindred` en un Mac, o en
`~/.local/share/kindred` en Linux.

Para ver el plan sin cambiar nada, añade `-s -- --dry-run` después de `bash`:

```bash
curl -fsSL https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.sh | bash -s -- --dry-run
```

> Como en Windows, puedes [leer install.sh](install.sh) antes de ejecutarlo. Para no
> ejecutarlo directamente desde internet, descarga [kindred.tar.gz](https://github.com/MrSharpBones/kindred/releases/latest/download/kindred.tar.gz), ábrelo
> para extraerlo y, en Terminal, ejecuta `bash install.sh` dentro de la carpeta extraída. En un Mac, usa
> Terminal para esto en vez de hacer doble clic: macOS no deja abrir con doble clic los
> scripts descargados en un ZIP.

**Opciones**, que se añaden después de `bash -s --` (con la línea) o de
`bash install.sh` (con la descarga):

| Opción | Qué hace |
| --- | --- |
| `--dry-run` | Revisa tu computadora y muestra el plan, sin cambiar nada |
| `--yes` | No pregunta antes de continuar |
| `--skip-models` | No descarga ahora los modelos de IA y de voz |
| `--skip-lmstudio` | No instala ni configura LM Studio, por ejemplo si lo usas en otra computadora |
| `--no-shortcuts` | No añade Kindred a Aplicaciones ni al menú de aplicaciones |
| `--no-launch` | No ofrece abrir Kindred al final |

### Qué hace el instalador

1. **Revisa tu computadora:** sistema, memoria, parte gráfica y espacio en disco.
2. **[uv](https://docs.astral.sh/uv/)**, una pequeña herramienta gratuita que descarga
   una copia privada de Python 3.12 para Kindred. No cambia el Python de tu sistema ni
   la configuración de tu terminal. Va en `~/.local/bin`.
3. **Un entorno de Python privado** en la carpeta `.venv` de Kindred, con los paquetes
   de Kindred.
4. **LM Studio.** Si ya tienes la aplicación LM Studio, Kindred la usa. Si no, el
   instalador instala **llmster**, el servicio oficial en segundo plano de LM Studio: el
   mismo motor, sin la ventana. Va en `~/.lmstudio`.
5. **El modelo de IA,** Gemma 4 E4B, de unos 6 GB. En un Mac con Apple Silicon, LM
   Studio elige la versión hecha para Mac.
6. **El modelo de reconocimiento de voz,** Whisper "small", de unos 0,5 GB.
7. **Un acceso directo.** En un Mac, una aplicación **Kindred** en la carpeta
   Aplicaciones de tu carpeta de inicio, que también aparece en Launchpad y Spotlight.
   En Linux, una entrada en el menú de aplicaciones.

### Abrir Kindred

Abre **Kindred** desde Aplicaciones, Launchpad o Spotlight (Mac) o desde el menú de
aplicaciones (Linux). O, en Terminal, ejecuta `start-kindred.sh` en la carpeta de
Kindred.

Se abre una ventana de Terminal. Es el motor de Kindred: **déjala abierta mientras
hablas; si la cierras, se cierra Kindred.** La aplicación se abre en su propia ventana
de Chrome, Edge, Chromium o Brave. Si no tienes ninguno de ellos, se abre en tu
navegador habitual; Kindred está probado en Chrome y Edge. El resto es igual que en
Windows: consulta [Abrir Kindred](#abrir-kindred), donde se explica cómo poner la
aplicación en español.

### Actualizar

Vuelve a ejecutar la línea de instalación. Descarga la última versión de Kindred encima
de la anterior y conserva tus conversaciones, recuerdos y ajustes. Si instalaste desde
un ZIP o con git, actualiza la carpeta (copia tus `memories` y `sessions`, o haz
`git pull`) y ejecuta `bash install.sh` en ella.

### Desinstalar

En Terminal, ejecuta el desinstalador de Kindred:

```bash
bash ~/Library/Application\ Support/Kindred/uninstall.sh     # Mac
bash ~/.local/share/kindred/uninstall.sh                     # Linux
```

Quita el acceso directo y el entorno de Python de Kindred. Pregunta antes de borrar tus
conversaciones y recuerdos, el modelo de voz y la carpeta de Kindred. No toca LM
Studio, el modelo de IA ni uv, y al final explica (en inglés) cómo quitarlos.

### Solución de problemas

**"LM Studio needs the system library libatomic."** ("LM Studio necesita la biblioteca
del sistema libatomic"). Deja que el instalador la instale, o ejecuta el comando que te
muestra, y vuelve a ejecutar el instalador.

**"LM Studio's 'lms' tool isn't set up yet."** ("la herramienta 'lms' de LM Studio aún
no está configurada"). Si tienes la aplicación LM Studio, ábrela una vez y termina sus
pantallas de bienvenida; luego vuelve a ejecutar el instalador.

**Las respuestas son muy lentas.** En Linux, comprueba que el controlador de la tarjeta
gráfica funciona (`nvidia-smi` para NVIDIA). En un Mac con Intel o sin tarjeta gráfica,
es normal que las respuestas sean lentas. También puedes probar un contexto más
pequeño: pon `context_length` en `8192` en `config.json` (consulta
[Configuration](README.md#configuration), en inglés).

**No me oye.** Primero pulsa **Probar mi micrófono** en la pantalla de inicio. En un
Mac, abre **Ajustes del Sistema > Privacidad y seguridad > Micrófono** y asegúrate de
que tu navegador tiene permiso. Luego comprueba el permiso de micrófono del propio
navegador para la página.

**Otra cosa.** Ejecuta el instalador con `--dry-run` y mira lo que dice. La información
de diagnóstico de Kindred está en su carpeta `logs`. Si no sabes cómo seguir,
[abre un issue](https://github.com/MrSharpBones/kindred/issues); puedes escribir en
español.

## Usar Kindred en tu teléfono

Kindred tiene un compañero opcional para el teléfono: habla desde tu teléfono en
cualquier parte de tu casa mientras tu computadora hace el trabajo, así que la batería
del teléfono casi no lo nota. Funciona en teléfonos Android y iPhone, en el navegador
del teléfono, sin instalar nada en él.

1. Abre Kindred en tu computadora como siempre.
2. Abajo en la pantalla de inicio, elige **📱 Usar en tu teléfono** y activa
   **Compañero en el teléfono**.
3. Si Windows pregunta si quieres dejar que Python use tus redes, elige **Permitir**.
4. Escanea el código QR con la cámara del teléfono y abre el enlace. El teléfono y la
   computadora tienen que estar en la misma red wifi.
5. El teléfono avisa de que la conexión no es privada. Es normal: la página viene de tu
   propia computadora, no de internet, y ninguna autoridad pública responde por una
   computadora de casa. Toca **Configuración avanzada** y luego **Acceder** (Android), o
   **Mostrar detalles** y luego **visitar este sitio web** (iPhone).
6. Permite el micrófono, escribe tu nombre y tu idioma, y empieza a hablar.

Para tener un ícono de Kindred en el teléfono, elige **Agregar a la pantalla de inicio**
en el menú del navegador. Deja Kindred abierto en la computadora mientras usas el
teléfono. El compañero sigue activado, incluso después de reiniciar, hasta que lo
desactives en el mismo lugar.

**En un iPhone:**

- Abre el enlace del código en **Safari**. Para añadir el ícono, toca el botón
  **Compartir** y luego **Agregar a pantalla de inicio**, y deja activado **Abrir como
  app web** si aparece. El ícono abre entonces Kindred a pantalla completa, como una
  aplicación, y sigue vinculado.
- Permite el micrófono cuando te lo pida. Kindred reproduce la voz por el altavoz:
  mientras habla, deja descansar el micrófono, porque un iPhone reproduce el sonido de
  una página por el auricular de las llamadas, muy bajo, mientras el micrófono está
  abierto. Con **Interrumpir hablando** activado, el micrófono sigue abierto, así que usa
  auriculares.
- Un iPhone deja de escuchar en una página web cuando se bloquea la pantalla o cambias
  a otra aplicación. Deja Kindred delante mientras hablas.
- Si el ícono de la pantalla de inicio solo muestra un error de conexión, usa el
  certificado de confianza de **Fuera de casa** (ver
  [Usar Kindred fuera de casa](#usar-kindred-fuera-de-casa)), con Tailscale en el iPhone:
  la página se abre entonces sin ningún aviso, también en casa.

**Quién puede usarlo:** solo los teléfonos que escanearon el código. Cualquier otra
persona en tu wifi ve una página que le pide escanearlo. Para desconectar todos los
teléfonos, elige **Desconectar todos los teléfonos** y luego escanea el nuevo código para
volver a conectar el tuyo. Mientras el compañero esté desactivado, Kindred solo se puede
usar en tu computadora.

**Si el teléfono no abre la página:**

- Comprueba que los dos estén en la misma red wifi: no en una red de invitados ni con
  datos móviles.
- **Windows:** puede que tu wifi esté configurada como red pública, o que Python se haya
  bloqueado. En **Configuración > Red e Internet > Wi-Fi**, abre tu red y elige **Red
  privada**. Luego, en **Seguridad de Windows > Firewall y protección de red > Permitir
  una aplicación a través del firewall**, marca **Privada** para Python.
- **Mac:** si el firewall está activado (**Ajustes del Sistema > Red > Firewall**),
  permite las conexiones entrantes para Python.
- **Linux:** si usas un firewall como ufw, permite el puerto:
  `sudo ufw allow 8766/tcp`.
- Si el panel dice que el compañero necesita una instalación más reciente, vuelve a
  ejecutar el instalador (consulta [Actualizar](#actualizar)).
- Si el router le da una dirección nueva a tu computadora, el enlace anterior deja de
  funcionar: vuelve a escanear el código.

## Usar Kindred fuera de casa

El compañero en el teléfono también funciona fuera de casa: con datos móviles, en el
trabajo, en casa de un amigo. Usa [Tailscale](https://tailscale.com), una aplicación
gratuita (para uso personal).

**Por qué Tailscale va en los dos dispositivos.** En casa, tu teléfono llega a tu
computadora por tu wifi. Fuera de casa no puede: tu router no deja entrar a internet, y
eso es lo que protege tu computadora. Tailscale une tus propios dispositivos en una
pequeña red privada propia, y **cada dispositivo tiene que estar en ella**: tu
computadora, para que se pueda llegar a ella, y tu teléfono, para llegar. Iniciar sesión
en los dos con la misma cuenta es lo que los pone en la misma red. Tus conversaciones van
directamente entre ellos, cifradas de extremo a extremo. Los servidores de Tailscale solo
los ayudan a encontrarse, y Kindred no tiene ningún servidor propio en medio. No hay que
cambiar nada en el router.

### Configurarlo (unos 10 minutos, una sola vez)

Hazlo en casa, con el teléfono en tu wifi, y en este orden:

1. **En tu computadora, en Kindred:** abre **📱 Usar en tu teléfono**, activa
   **Compañero en el teléfono** y mira en **Fuera de casa**. Cada paso se marca en cuanto
   funciona.
   - **Instalar Tailscale.** En Windows, Kindred lo instala con winget en una ventana que
     puedes seguir; Windows te pide que confirmes. Si no, abre la página de descarga
     (Mac) o muestra una línea para ejecutar en una terminal (Linux).
   - **Iniciar sesión.** Elige **Iniciar sesión** y entra con Google, Microsoft, Apple o
     GitHub. (En Linux, ejecuta `sudo tailscale up` y abre el enlace que muestra.)
     Recuerda qué cuenta usaste: el teléfono necesita la misma.
2. **En tu teléfono:** instala **Tailscale** desde Play Store o App Store, ábrelo, inicia
   sesión con **la misma cuenta** y actívalo. Android pregunta si permites una conexión
   VPN, y el iPhone pide añadir una configuración VPN: permítelo. Es la red privada de
   Tailscale, no un servicio que vea lo que navegas. Cuando está activo, tu computadora
   aparece en la lista de dispositivos de la aplicación Tailscale.
3. **Vincula, o vuelve a vincular:** con los dos conectados, el código QR de **📱 Usar en
   tu teléfono** también lleva la dirección de Tailscale de tu computadora. Escanéalo
   **ahora**, aunque ya lo hubieras vinculado: un código escaneado antes de configurar
   Tailscale no tiene esa dirección.
   - **La aplicación Kindred para Android:** escanea el código desde la aplicación. Si ya
     estaba vinculada y dice que no encuentra tu computadora, elige ahí **Escanear el
     código otra vez**. También sirve **Escribir la dirección**: escribe la dirección de
     Tailscale que aparece bajo el código.
   - **El navegador de un teléfono (también iPhone):** escanea el segundo código, en
     **Fuera de casa**, y guarda la página en favoritos o añádela a la pantalla de
     inicio. El navegador muestra el mismo aviso único que en casa.
4. **Pruébalo:** apaga el wifi del teléfono, deja Tailscale activo y abre Kindred. La
   tercera comprobación en tu computadora, **Tu teléfono se conecta**, se pone en verde
   la primera vez que tu teléfono llega a Kindred a través de Tailscale.

### Cada vez que estés fuera

- **Tu computadora** tiene que estar encendida, sin suspender, con Kindred abierto y
  Tailscale activo. Kindred la mantiene despierta mientras el compañero está activado
  (ver más abajo).
- **Tu teléfono** necesita Tailscale activo. Si Kindred estaba abierto antes de activarlo,
  cierra Kindred y vuelve a abrirlo.
- **La aplicación para Android** prueba primero la dirección de casa y luego la de
  Tailscale, así que no tienes que elegir. Fuera de casa puede tardar unos segundos en
  conectar.

### Si algo no funciona

- **La aplicación dice que no encuentra tu computadora, en casa o fuera.** Seguramente la
  vinculaste antes de configurar Tailscale: escanea el código otra vez (paso 3). Luego
  comprueba que Tailscale está activo en los dos dispositivos.
- **Funciona en casa pero no fuera.** Abre la aplicación Tailscale en tu teléfono: ¿está
  activa, y aparece tu computadora en su lista de dispositivos? Si no aparece, tiene
  iniciada la sesión con otra cuenta: cierra la sesión en uno y entra con la cuenta del
  otro.
- **Funcionaba y dejó de funcionar.** A veces el teléfono apaga Tailscale para ahorrar
  batería. Vuelve a activarlo y, en Android, pon el uso de batería de Tailscale en **Sin
  restricciones** en su información de la aplicación. Comprueba también que tu
  computadora no se suspendió ni se cerró Kindred.
- **Windows:** puede que Windows trate la red de Tailscale como pública y la bloquee. Si
  la tercera comprobación muestra **!**, elige **Permitir en el firewall de Windows**.
  Kindred añade una sola regla que deja entrar solo a dispositivos de Tailscale, y solo
  al puerto de Kindred, después de que Windows te pida confirmación.
- **Linux con ufw:** `sudo ufw allow in on tailscale0 to any port 8766 proto tcp`.
- **En casa, el teléfono deja de llegar a tu computadora por wifi al activar Tailscale.**
  En la aplicación Tailscale del teléfono, comprueba que **Exit node** (nodo de salida)
  está en ninguno, o activa **Allow LAN access**. Mientras tanto, Kindred sigue
  conectando a través de Tailscale.

### Ajustes opcionales

**Sin el aviso en los navegadores:** si activas los certificados HTTPS en la [consola de
administración de Tailscale](https://login.tailscale.com/admin/dns) (página DNS), puedes
activar **Certificado de confianza para navegadores** en Kindred. Los navegadores abren
entonces la dirección `…ts.net` sin aviso. La pega: esos certificados aparecen en
registros públicos de transparencia de certificados, así que el nombre de Tailscale de tu
computadora (como `mi-pc.tail1234.ts.net`) se vuelve público. Eso no deja entrar a nadie,
porque solo tus propios dispositivos pueden llegar a ella, pero está desactivado salvo que
lo actives. La aplicación para Android funciona de las dos formas.

**Mantener esta computadora despierta:** una computadora suspendida no puede responder a
tu teléfono. Mientras el compañero está activado, Kindred impide que la computadora se
suspenda (la pantalla sí puede apagarse). Desactívalo en **Fuera de casa** si prefieres.
Termina cuando desactivas el compañero o cierras Kindred.

## Instalar a mano

Si prefieres hacerlo tú mismo, en cualquier sistema:

1. Instala [LM Studio](https://lmstudio.ai). Descarga el modelo `google/gemma-4-e4b`
   (en la pestaña **Discover** de LM Studio, o con `lms get google/gemma-4-e4b`).
   Asegúrate de que la herramienta de línea de comandos `lms` está configurada; LM
   Studio lo hace la primera vez que se abre.
2. Instala Python 3.11, 3.12 o 3.13.
3. En la carpeta de Kindred, crea un entorno e instala los paquetes:

   ```
   python -m venv .venv
   .venv/bin/pip install -r requirements.txt      # Windows: .venv\Scripts\pip
   ```

4. Abre Kindred:

   ```
   .venv/bin/python server.py                     # Windows: .venv\Scripts\python server.py
   ```

   Arranca el servidor de LM Studio, carga el modelo y abre la aplicación. Si no se abre
   nada, ve a http://127.0.0.1:8765.

Kindred se desarrolla en Windows. El instalador de Mac y Linux se prueba
automáticamente en máquinas limpias con macOS y Ubuntu, sin el modelo de IA. Los
informes desde Mac y PC con Linux reales, y las correcciones, son bienvenidos.
