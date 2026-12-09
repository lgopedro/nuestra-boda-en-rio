#!/usr/bin/env python3
"""Genera el pase de la boda para Apple Wallet y Google Wallet.

Las credenciales NUNCA se guardan en el repositorio: se leen de variables de
entorno (en GitHub, de los "Secrets" del repositorio). Ver pase/LEEME.md.

Apple Wallet  -> pase/boda.pkpass       (necesita APPLE_PASS_TYPE_ID, APPLE_TEAM_ID,
                                          APPLE_P12_BASE64 o APPLE_P12, APPLE_P12_PASSWORD)
Google Wallet -> enlace en pase/wallet.json (necesita GOOGLE_ISSUER_ID y
                                          GOOGLE_SA_JSON o GOOGLE_SA_JSON_FILE)

La invitación lee pase/wallet.json y solo muestra los botones que existan.
"""
import base64, hashlib, json, os, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SITIO = "https://lgopedro.github.io/nuestra-boda-en-rio/"
ID_PASE = "boda-skarlet-pedro-20270320"

# ---------- Datos de la boda (un solo lugar para editarlos) ----------
NOMBRES = "Skarlet & Pedro"
FECHA_TXT = "Sábado 20 de marzo de 2027"
LLEGADA_ISO = "2027-03-20T08:30:00-03:00"
CEREMONIA_ISO = "2027-03-20T09:00:00-03:00"
FIN_ISO = "2027-03-20T15:00:00-03:00"
LUGAR = "Chalé (A)MAR"
DIRECCION = ("Rua Beira Mar, 70, esquina com Rua São Paulo, Monte Alto, "
             "Arraial do Cabo - RJ, 28930-000, Brasil")
MAPS = ("https://www.google.com/maps/search/?api=1&query=Rua%20Beira%20Mar%2070%2C%20"
        "Monte%20Alto%2C%20Arraial%20do%20Cabo%20-%20RJ%2C%2028930-000%2C%20Brasil")
ITINERARIO = ("Viernes 19 · Noche: cena de ensayo\n"
              "Sábado 20 · 8:30 AM: llegada de invitados\n"
              "Sábado 20 · 9:00 AM: ceremonia frente al mar\n"
              "Sábado 20 · 10:00 AM: café da manhã\n"
              "Sábado 20 · 12:00 PM: paseo en barco")
VESTIMENTA = ("Elegante playero. Ellas: vestidos largos o midi en tonos cálidos; "
              "sandalias planas o tacón ancho. Ellos: lino en tonos cálidos o tierra, "
              "sin corbata.")
MENSAJE = ("Gracias por acompañarnos en este camino. Celebrar este día contigo, "
           "frente al mar, es el regalo más bonito.")


def env(nombre):
    v = os.environ.get(nombre, "").strip()
    return v or None


# =====================================================================
# Apple Wallet
# =====================================================================
def pass_json(pass_type_id, team_id):
    return {
        "formatVersion": 1,
        "passTypeIdentifier": pass_type_id,
        "teamIdentifier": team_id,
        "serialNumber": ID_PASE,
        "organizationName": NOMBRES,
        "description": "Invitación a la boda de Skarlet y Pedro",
        "backgroundColor": "rgb(115,112,72)",
        "foregroundColor": "rgb(242,235,213)",
        "labelColor": "rgb(214,206,168)",
        "relevantDate": LLEGADA_ISO,
        "sharingProhibited": False,
        "semantics": {
            "eventName": "Boda de Skarlet y Pedro",
            "eventType": "PKEventTypeGeneric",
            "eventStartDate": CEREMONIA_ISO,
            "eventEndDate": FIN_ISO,
            "venueName": LUGAR,
        },
        "eventTicket": {
            "headerFields": [
                {"key": "fecha", "label": "SÁBADO", "value": "20.03.2027"}
            ],
            "secondaryFields": [
                {"key": "llegada", "label": "LLEGADA", "value": "8:30 AM"},
                {"key": "ceremonia", "label": "CEREMONIA", "value": "9:00 AM"},
                {"key": "vestimenta", "label": "DRESS CODE", "value": "Elegante playero",
                 "textAlignment": "PKTextAlignmentRight"},
            ],
            "auxiliaryFields": [
                {"key": "lugar", "label": "LUGAR", "value": LUGAR},
                {"key": "ciudad", "label": "CIUDAD", "value": "Arraial do Cabo, RJ",
                 "textAlignment": "PKTextAlignmentRight"},
            ],
            "backFields": [
                {"key": "mensaje", "label": NOMBRES, "value": MENSAJE},
                {"key": "direccion", "label": "Dirección", "value": DIRECCION},
                {"key": "mapa", "label": "Cómo llegar",
                 "attributedValue": f"<a href='{MAPS}'>Abrir en Google Maps</a>", "value": MAPS},
                {"key": "itinerario", "label": "Itinerario", "value": ITINERARIO},
                {"key": "dress", "label": "Código de vestimenta", "value": VESTIMENTA},
                {"key": "web", "label": "Invitación",
                 "attributedValue": f"<a href='{SITIO}'>Ver la invitación</a>", "value": SITIO},
            ],
        },
        "barcodes": [{
            "format": "PKBarcodeFormatQR",
            "message": SITIO,
            "messageEncoding": "iso-8859-1",
            "altText": "20 · 03 · 2027",
        }],
    }


WWDR_URL = "https://www.apple.com/certificateauthority/AppleWWDRCAG4.cer"


def cargar_wwdr():
    from cryptography import x509
    ruta = env("APPLE_WWDR")
    datos = Path(ruta).read_bytes() if ruta else urllib.request.urlopen(WWDR_URL, timeout=30).read()
    try:
        return x509.load_der_x509_certificate(datos)
    except ValueError:
        return x509.load_pem_x509_certificate(datos)


def generar_apple():
    pass_type_id, team_id = env("APPLE_PASS_TYPE_ID"), env("APPLE_TEAM_ID")
    p12 = env("APPLE_P12_BASE64")
    p12_bytes = base64.b64decode(p12) if p12 else (
        Path(env("APPLE_P12")).read_bytes() if env("APPLE_P12") else None)
    if not (pass_type_id and team_id and p12_bytes):
        print("Apple Wallet: faltan credenciales, se omite.")
        return None
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.serialization import pkcs7, pkcs12

    clave, cert, _ = pkcs12.load_key_and_certificates(
        p12_bytes, (env("APPLE_P12_PASSWORD") or "").encode() or None)
    archivos = {"pass.json": json.dumps(pass_json(pass_type_id, team_id),
                                        ensure_ascii=False, indent=2).encode("utf-8")}
    for img in sorted((AQUI / "imagenes" / "apple").glob("*.png")):
        archivos[img.name] = img.read_bytes()
    manifiesto = json.dumps({n: hashlib.sha1(b).hexdigest() for n, b in archivos.items()},
                            indent=2).encode()
    firma = (pkcs7.PKCS7SignatureBuilder().set_data(manifiesto)
             .add_signer(cert, clave, hashes.SHA256())
             .add_certificate(cargar_wwdr())
             .sign(serialization.Encoding.DER,
                   [pkcs7.PKCS7Options.DetachedSignature, pkcs7.PKCS7Options.Binary]))
    salida = AQUI / "boda.pkpass"
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in archivos.items():
            z.writestr(n, b)
        z.writestr("manifest.json", manifiesto)
        z.writestr("signature", firma)
    print(f"Apple Wallet: {salida} listo.")
    # ?v= evita que el teléfono descargue una copia vieja tras un cambio
    return f"boda.pkpass?v={int(time.time())}"


# =====================================================================
# Google Wallet (pase genérico, el mismo para todos los invitados)
# =====================================================================
def txt(v):
    return {"defaultValue": {"language": "es", "value": v}}


def token_google(cuenta):
    import jwt
    ahora = int(time.time())
    afirmacion = jwt.encode({
        "iss": cuenta["client_email"],
        "scope": "https://www.googleapis.com/auth/wallet_object.issuer",
        "aud": "https://oauth2.googleapis.com/token",
        "iat": ahora, "exp": ahora + 3600,
    }, cuenta["private_key"], algorithm="RS256")
    datos = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": afirmacion}).encode()
    with urllib.request.urlopen("https://oauth2.googleapis.com/token", datos, timeout=30) as r:
        return json.load(r)["access_token"]


def guardar_google(acceso, url, cuerpo):
    """Crea el recurso; si ya existe, lo actualiza con los datos nuevos."""
    def pedir(metodo, destino):
        req = urllib.request.Request(destino, json.dumps(cuerpo).encode(), method=metodo,
                                     headers={"Authorization": "Bearer " + acceso,
                                              "Content-Type": "application/json"})
        return urllib.request.urlopen(req, timeout=30)
    try:
        pedir("POST", url)
    except urllib.error.HTTPError as e:
        if e.code != 409:
            raise SystemExit(f"Google Wallet respondió {e.code}: {e.read().decode()[:500]}")
        pedir("PUT", f"{url}/{urllib.parse.quote(cuerpo['id'])}")


def generar_google():
    issuer = env("GOOGLE_ISSUER_ID")
    sa = env("GOOGLE_SA_JSON")
    if not sa and env("GOOGLE_SA_JSON_FILE"):
        sa = Path(env("GOOGLE_SA_JSON_FILE")).read_text()
    if not (issuer and sa):
        print("Google Wallet: faltan credenciales, se omite.")
        return None
    import jwt  # PyJWT
    cuenta = json.loads(sa)
    clase_id = f"{issuer}.boda_skarlet_pedro"
    clase = {
        "id": clase_id,
        "issuerName": NOMBRES,
        "multipleDevicesAndHoldersAllowedStatus": "MULTIPLE_HOLDERS",
    }
    objeto = {
        "id": f"{issuer}.{ID_PASE.replace('-', '_')}",
        "classId": clase_id,
        "state": "ACTIVE",
        "cardTitle": txt("Nuestra boda"),
        "header": txt(NOMBRES),
        "subheader": txt(FECHA_TXT),
        "hexBackgroundColor": "#737048",
        "logo": {"sourceUri": {"uri": SITIO + "pase/imagenes/google/logo.png"},
                 "contentDescription": txt("Monograma S P")},
        "heroImage": {"sourceUri": {"uri": SITIO + "pase/imagenes/google/hero.png"},
                      "contentDescription": txt("Skarlet y Pedro, 20 de marzo de 2027")},
        "textModulesData": [
            {"id": "llegada", "header": "Llegada", "body": "8:30 AM"},
            {"id": "ceremonia", "header": "Ceremonia", "body": "9:00 AM, frente al mar"},
            {"id": "lugar", "header": LUGAR, "body": DIRECCION},
            {"id": "itinerario", "header": "Itinerario", "body": ITINERARIO},
            {"id": "dress", "header": "Dress code", "body": VESTIMENTA},
            {"id": "mensaje", "header": "Con cariño", "body": MENSAJE},
        ],
        "linksModuleData": {"uris": [
            {"id": "web", "uri": SITIO, "description": "Ver la invitación"},
            {"id": "mapa", "uri": MAPS, "description": "Cómo llegar"},
        ]},
        "barcode": {"type": "QR_CODE", "value": SITIO, "alternateText": "20 · 03 · 2027"},
        "validTimeInterval": {"end": {"date": "2027-03-21T23:59:00-03:00"}},
    }
    # Se crean (o actualizan) la clase y el objeto en Google y el enlace solo los
    # nombra: así el enlace es corto y funciona en cualquier navegador.
    acceso = token_google(cuenta)
    api = "https://walletobjects.googleapis.com/walletobjects/v1/"
    guardar_google(acceso, api + "genericClass", clase)
    guardar_google(acceso, api + "genericObject", objeto)
    token = jwt.encode({
        "iss": cuenta["client_email"],
        "aud": "google",
        "typ": "savetowallet",
        "iat": int(time.time()),
        "origins": ["https://lgopedro.github.io"],
        "payload": {"genericObjects": [{"id": objeto["id"], "classId": clase_id}]},
    }, cuenta["private_key"], algorithm="RS256", headers={"kid": cuenta.get("private_key_id")})
    enlace = "https://pay.google.com/gp/v/save/" + token
    print(f"Google Wallet: enlace listo ({len(enlace)} caracteres).")
    return enlace


def main():
    ruta = AQUI / "wallet.json"
    estado = json.loads(ruta.read_text()) if ruta.exists() else {}
    apple, google = generar_apple(), generar_google()
    if apple:
        estado["apple"] = apple
    if google:
        estado["google"] = google
    if not (apple or google):
        print("No se generó nada: revisa los secretos (ver pase/LEEME.md).")
        sys.exit(1)
    ruta.write_text(json.dumps(estado, indent=2) + "\n")
    print(f"{ruta} actualizado.")


if __name__ == "__main__":
    main()
