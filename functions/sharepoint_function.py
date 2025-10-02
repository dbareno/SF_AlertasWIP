from office365.runtime.auth.user_credential import UserCredential
from office365.sharepoint.client_context import ClientContext
from office365.sharepoint.files.file import File
import pandas as pd
import json
from io import BytesIO

"""
Clase encargada de conectarse a un sitio de SharePoint, autenticar al usuario
y descargar archivos Excel desde una ubicación específica del sitio para cargarlos en Pandas.
"""


class SharePointConnector:

    @staticmethod
    def obtener_excel_plan_corte(hoja):
        """
        Descarga un archivo Excel desde SharePoint y retorna el contenido de la hoja especificada como DataFrame.

        Requiere un archivo de configuración `datos_sharepoint.json` con:
        {
            "username": "usuario@empresa.com",
            "password": "contraseña"
        }

        :param hoja: Nombre de la hoja dentro del Excel a cargar.
        :return: DataFrame con el contenido de la hoja, o None si ocurre error.
        """
        try:
            # Leer credenciales desde archivo JSON
            with open("data_loader/datos_sharepoint.json", "r") as file:
                credentials = json.load(file)
            site_url = "https://agpglass.sharepoint.com/sites/EquipoPlaneacinColombia"
            username = credentials["username"]
            password = credentials["password"]
            # Autenticación con SharePoint
            ctx = ClientContext(site_url).with_credentials(
                UserCredential(username, password)
            )
            print("Conexión a SharePoint establecida correctamente.")
            # Rutas dentro de la biblioteca de documentos
            biblioteca_nombre = (
                "Documentos Compartilhados"  # También puede ser "Shared Documents"
            )
            carpeta_general = "General"
            carpeta_frente = "Frente de liberación"
            archivo_nombre = "Historico Lotes.xlsx"

            ruta_relativa = f"{biblioteca_nombre}/{carpeta_general}/{carpeta_frente}/{archivo_nombre}"
            print(f"Intentando descargar: {ruta_relativa} para la hoja '{hoja}'")

            # Descargar archivo binario desde SharePoint
            response = File.open_binary(
                ctx, f"/sites/EquipoPlaneacinColombia/{ruta_relativa}"
            )
            bytes_file_obj = BytesIO(response.content)

            # Leer archivo Excel con Pandas
            print(f"Cargando hoja '{hoja}' en Pandas...")
            df = pd.read_excel(bytes_file_obj, sheet_name=hoja)
            print("Archivo descargado y cargado correctamente.")

            return df

        except Exception as e:
            print(f"❌ Error al descargar el archivo: {e}")
            return None
