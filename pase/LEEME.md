# Pase de la boda para Apple Wallet y Google Wallet

La invitación ya tiene los botones. Se muestran solos cuando el pase existe:
**Agregar a Apple Wallet** en iPhone y **Agregar a Google Wallet** en Android.
Mientras tanto, el botón **Guardar en mi calendario** funciona en ambos
(en iPhone abre el calendario del teléfono con `boda.ics`).

El diseño ya está listo (`pase/imagenes/`) y los textos están en
`pase/generar_pase.py`. Solo faltan las credenciales para firmarlo.

> Nunca subas certificados ni claves al repositorio ni las pegues en el chat.
> Van solo en **Settings → Secrets and variables → Actions** del repositorio.

## Apple Wallet (iPhone)

1. Inscríbete en el Apple Developer Program (99 USD al año): https://developer.apple.com/programs/enroll/
2. En https://developer.apple.com/account/resources/identifiers/list/passTypeId crea un
   **Pass Type ID**, por ejemplo `pass.io.github.lgopedro.boda`.
3. En ese Pass Type ID pulsa **Create Certificate**. Te pedirá un archivo CSR:
   en un Mac, abre *Acceso a Llaveros → Asistente de certificados → Solicitar un certificado a una autoridad*,
   guárdalo en disco y súbelo. Descarga el `.cer` y ábrelo con doble clic.
4. En *Acceso a Llaveros* busca el certificado "Pass Type ID: …", clic derecho →
   **Exportar** como `.p12` con una contraseña.
5. Convierte el `.p12` a texto en la Terminal: `base64 -i boda.p12 | pbcopy`
6. Crea estos secretos en GitHub:
   - `APPLE_PASS_TYPE_ID`: el identificador del paso 2
   - `APPLE_TEAM_ID`: tu Team ID (10 caracteres, en https://developer.apple.com/account → Membership)
   - `APPLE_P12_BASE64`: lo que copiaste en el paso 5
   - `APPLE_P12_PASSWORD`: la contraseña del paso 4

## Google Wallet (Android)

1. Entra a https://pay.google.com/business/console con tu cuenta de Google, crea el
   perfil de empresa y activa **Google Wallet API**. Anota el **Issuer ID** (un número largo).
2. En https://console.cloud.google.com crea un proyecto, activa **Google Wallet API**
   y crea una **cuenta de servicio** (IAM → Cuentas de servicio). En "Claves" crea una clave **JSON** y descárgala.
3. Vuelve a la consola de Google Pay & Wallet → **Usuarios** e invita el correo de esa
   cuenta de servicio con rol **Desarrollador**.
4. Pide **acceso de publicación** (*Publishing access*) en la consola. Hasta que Google lo
   apruebe, el pase solo lo pueden guardar las cuentas que agregues como usuarios de prueba.
5. Crea estos secretos en GitHub:
   - `GOOGLE_ISSUER_ID`: el número del paso 1
   - `GOOGLE_SA_JSON`: el contenido completo del archivo JSON del paso 2

## Generar el pase

En GitHub: **Actions → Generar pase de Wallet → Run workflow**. Firma el pase,
actualiza `pase/wallet.json` (y sube `pase/boda.pkpass`) y en un par de minutos
aparecen los botones en la invitación. Puedes hacerlo con solo Apple, solo Google o ambos.
Si cambias algún dato de la boda, edita `pase/generar_pase.py` y vuelve a ejecutarlo.
