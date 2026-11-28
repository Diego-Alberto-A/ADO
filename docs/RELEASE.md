# Publicar Crosswalker

Guía para preparar, verificar y firmar la app antes de subirla a Google Play.
La clave de firma depende de la cuenta de quien publica y se administra fuera del repositorio.

- **Versión:** 1.0 (`versionCode = 1`, `versionName = "1.0"`), etiquetada como `v1.0`.
- **applicationId:** `com.crosswalker.game`
- **minSdk:** 24 (Android 7.0) · **targetSdk:** 37
- **Permisos:** el juego funciona sin permiso de Internet ni permisos sensibles.

> El paquete Kotlin interno sigue siendo `com.example.crosswalker` (es el
> `namespace` de Gradle, visible solo en el código). Play solo mira el
> `applicationId`, así que no hace falta renombrarlo; cambiarlo obligaría a
> mover todos los archivos fuente sin ningún beneficio externo.

## 1. Requisitos

- JDK 25 para el daemon de Gradle y el SDK de Android (API 37).
- Android Studio, o solo la línea de comandos con `local.properties` apuntando al SDK:
  ```
  sdk.dir=/ruta/a/Android/Sdk
  ```

Comprueba que compila antes de tocar la firma:

```bash
./gradlew testDebugUnitTest
./gradlew assembleDebug
```

## 2. Crear el keystore de firma

**Este paso lo hace quien publica, una sola vez.** El keystore es la identidad
de la app en Google Play: si se pierde, no se pueden volver a publicar
actualizaciones nunca más. Guárdalo con copia de seguridad y fuera del repositorio.

```bash
keytool -genkeypair -v \
  -keystore crosswalker-release.jks \
  -alias crosswalker \
  -keyalg RSA -keysize 2048 -validity 10000
```

Después copia la plantilla y rellena los cuatro valores:

```bash
cp keystore.properties.example keystore.properties
```

```properties
storeFile=/ruta/absoluta/a/crosswalker-release.jks
storePassword=<la contraseña del keystore>
keyAlias=crosswalker
keyPassword=<la contraseña de la clave>
```

`keystore.properties`, `*.jks` y `*.keystore` están en `.gitignore`. No los subas
al repositorio ni los mandes por chat o correo.

Si no existe `keystore.properties`, el proyecto sigue compilando: el release sale
**sin firmar** (`app-release-unsigned.apk`), que no se puede instalar ni subir.
Es el comportamiento esperado, no un error de configuración.

## 3. Generar el artefacto

Google Play exige un Android App Bundle (`.aab`):

```bash
./gradlew bundleRelease
# -> app/build/outputs/bundle/release/app-release.aab
```

Para probar en un dispositivo real antes de subirlo, un APK firmado:

```bash
./gradlew assembleRelease
# -> app/build/outputs/apk/release/app-release.apk
adb install -r app/build/outputs/apk/release/app-release.apk
```

Verifica la firma:

```bash
$ANDROID_HOME/build-tools/<versión>/apksigner verify --print-certs \
  app/build/outputs/apk/release/app-release.apk
```

**Guarda `app/build/outputs/mapping/release/mapping.txt`** de cada versión que
publiques y súbelo a Play Console. El release va minificado con R8, así que sin
ese archivo los informes de errores llegan ilegibles.

## 4. Subir a Play Console

1. Crea la app en [Play Console](https://play.google.com/console) y sube el `.aab`.
2. **Firma de apps de Play:** acepta que Google gestione la clave de firma
   (recomendado). Tu keystore pasa a ser la clave de *carga*; sigue siendo
   imprescindible conservarlo.
3. **Seguridad de los datos.** El juego guarda el avance y los ajustes de sonido y
   consejos en `SharedPreferences` privado. Android puede respaldar esas preferencias
   según la configuración del dispositivo. Los enlaces de los créditos se abren
   mediante el sistema cuando el jugador los toca.
4. **Clasificación de contenido:** rellena el cuestionario. Es un juego educativo
   sin violencia, compras ni publicidad.
5. **Público objetivo:** si lo diriges a menores de 13 años, Play activa requisitos
   extra (Families Policy). Tenlo en cuenta: el juego es claramente infantil.
6. **Ficha de Play:** hacen falta icono de 512×512, gráfico destacado de 1024×500
   y al menos dos capturas de pantalla. El icono del launcher está en
   `assets/game/res/mipmap-*`; las capturas hay que tomarlas del juego.
7. **Política de privacidad:** Play la exige por URL incluso sin recogida de datos.

## 5. Publicar una actualización

Sube `versionCode` en `app/build.gradle.kts` (debe ser estrictamente mayor que el
de la versión anterior) y `versionName` si corresponde. Firma con **el mismo**
keystore y vuelve a `bundleRelease`.

## Revisión de seguridad

El [OWASP Mobile Top 10 de 2024](https://owasp.github.io/www-project-mobile-top-10/2023-risks/)
identifica riesgos. Los controles verificables se describen en
[OWASP MASVS](https://mas.owasp.org/MASVS/).

| Riesgo | Revisión para Crosswalker |
| --- | --- |
| M1 · Credenciales | El juego no tiene cuentas ni tokens. La configuración y la clave de firma se administran fuera del APK. |
| M2 · Cadena de suministro | El wrapper fija Gradle 9.9.3 con su SHA-256. El complemento de Compose usa Kotlin 2.4.21 y las pruebas locales usan JSON-java 20260719. El escaneo de publicación debe usar las versiones resueltas de Gradle, incluidas las dependencias transitivas. |
| M3 · Autenticación y autorización | El juego es local y no tiene sesiones, cuentas ni recursos de servidor. |
| M4 · Validación de entradas y salidas | La campaña se carga desde los recursos del APK. La actividad pública solo declara el filtro de inicio. Los enlaces de los créditos son HTTPS y se entregan al navegador mediante el sistema. |
| M5 · Comunicación | La app no solicita permiso de Internet y declara el bloqueo de tráfico sin cifrar. |
| M6 · Privacidad | Se guarda el progreso y las preferencias de sonido y consejos. Las pruebas revisan los permisos y las reglas de copia de seguridad. |
| M7 · Protección del binario | La variante release usa R8. La firma del APK de publicación se verifica con el comando de la sección 3 cuando se genera con la clave correspondiente. |
| M8 · Configuración | Las pruebas verifican que la variante de producción no sea depurable y que los componentes internos no queden disponibles para otras apps. |
| M9 · Almacenamiento | Las preferencias se guardan con `MODE_PRIVATE`. Las reglas de respaldo solo incluyen `crosswalker.xml`; en Android 12 o superior el respaldo en la nube requiere capacidad de cifrado. |
| M10 · Criptografía | El juego no implementa criptografía ni almacena secretos de usuarios. Android gestiona el respaldo y la firma. |

Ejecuta las pruebas sobre el manifiesto fuente y el manifiesto de producción,
que incluye las declaraciones aportadas por las bibliotecas.

```bash
./gradlew :app:processReleaseMainManifest
python3 tools/test_release_security.py --release-manifest \
  app/build/intermediates/merged_manifest/release/processReleaseMainManifest/AndroidManifest.xml
```

Para revisar el manifiesto fuente y las reglas de respaldo en un entorno sin
Android SDK, ejecuta `python3 tools/test_release_security.py`.
Para compilar y revisar la variante completa, ejecuta
`./gradlew :app:testDebugUnitTest :app:lintRelease :app:assembleRelease`.

## Licencias de bibliotecas y recursos

El arte parte del [Kenney RPG Urban pack](https://kenney.nl) (CC0). Las licencias
de los recursos incluidos están en `assets/game/files/`, y el material fuente y
los créditos en `assets/source/`. Revísalo antes de publicar para que la
atribución de la ficha de Play sea correcta.

El APK incluye la [licencia Apache 2.0 de AndroidX](https://github.com/androidx/androidx/blob/androidx-main/LICENSE.txt)
en `assets/licenses/Apache-2.0.txt`. Al distribuir, conserva también los avisos
que correspondan a las bibliotecas efectivamente empaquetadas.
