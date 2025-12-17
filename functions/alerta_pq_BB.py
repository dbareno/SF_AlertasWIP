from dotenv import dotenv_values
from functions.sql_utilities import SqlUtilities
from functions.alerta_whatsapp import BotWhatsapp
from datetime import datetime, timedelta
import pandas as pd
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np


class alerta_piezas_quietas_BB: 
    def obtener_timestamp_turno_actual(self,ahora):
        
        dia_semana = ahora.weekday()

        if dia_semana == 0 and ahora.hour >= 21:
            inicio_turno = ahora.replace(hour=21, minute=0, second=0, microsecond=0)
            fin_turno = inicio_turno + timedelta(hours=8)
            turno=1
        elif dia_semana in [1, 2, 3, 4, 5] and ahora.hour >= 20:
            inicio_turno = ahora.replace(hour=20, minute=0, second=0, microsecond=0)
            fin_turno = inicio_turno + timedelta(hours=9)
            turno=1
        elif dia_semana == 0 and ahora >= ahora.replace(hour=5) and ahora < ahora.replace(hour=13):
            inicio_turno = ahora.replace(hour=5, minute=0, second=0, microsecond=0)
            fin_turno = inicio_turno + timedelta(hours=8)
            turno=2
        elif dia_semana in [1, 2, 3, 4] and ahora >= ahora.replace(hour=5) and ahora < ahora.replace(hour=12, minute=30):
            inicio_turno = ahora.replace(hour=5, minute=0, second=0, microsecond=0)
            fin_turno = inicio_turno + timedelta(hours=7.5)
            turno=2
        elif dia_semana == 5 and ahora >= ahora.replace(hour=5) and ahora < ahora.replace(hour=11):
            inicio_turno = ahora.replace(hour=5, minute=0, second=0, microsecond=0)
            fin_turno = inicio_turno + timedelta(hours=6)
            turno=2
        elif dia_semana == 0 and ahora >= ahora.replace(hour=13) and ahora < ahora.replace(hour=21):
            inicio_turno = ahora.replace(hour=13, minute=0, second=0, microsecond=0)
            fin_turno = inicio_turno + timedelta(hours=8)
            turno=3
        elif dia_semana in [1, 2, 3, 4] and ahora >= ahora.replace(hour=12, minute=30) and ahora < ahora.replace(hour=20):
            inicio_turno = ahora.replace(hour=12, minute=30, second=0, microsecond=0)
            fin_turno = inicio_turno + timedelta(hours=7.5)
            turno=3
        elif dia_semana == 5 and ahora >= ahora.replace(hour=11) and ahora < ahora.replace(hour=17):
            inicio_turno = ahora.replace(hour=11, minute=0, second=0, microsecond=0)
            fin_turno = inicio_turno + timedelta(hours=6)
            turno=3
        elif ahora.hour < 5:
            ayer = ahora - timedelta(days=1)
            if ayer.weekday() in [1, 2, 3, 4, 5]:
                inicio_turno = ayer.replace(hour=20, minute=0, second=0, microsecond=0)
                fin_turno = inicio_turno + timedelta(hours=9)
                turno=1
            elif ayer.weekday() == 0:
                inicio_turno = ayer.replace(hour=21, minute=0, second=0, microsecond=0)
                fin_turno = inicio_turno + timedelta(hours=8)
                turno=1
            else:
                return None, None, None
        else:
            return None, None,None
        

        #print(f"[INFO] Turno actual: {inicio_turno} a {fin_turno} turno {turno}")
        return inicio_turno, fin_turno,turno
    
    def obtener_datos_horas(self):
        query = """
        SELECT FechaRegistro, Orden, KeyModel,Puestodetrabajo, CodTipoPieza AS tipoPieza, Vehiculo, NivelAGP AS Nivel,
        HorasQuietas AS Horas, ColorTOC
        FROM [dbo].[TCAL_CALENDARIO_COLOMBIA_DIRECT] WHERE
            TIPO_NOTIFI IN ('APPROVED', 'APROBADO') AND
            Orden LIKE '1%'	AND HorasQuietas >= 8 AND
            Puestodetrabajo > '06' AND Mercado not in ('Benteler')	
        ORDER BY Puestodetrabajo,Horas DESC

        """
        calendario=SqlUtilities.get_database_cal(query)
        return calendario
    def obtener_next_pto(self):
        query = """
        select ORDEN,FECHA,HORA,ZFER,DESC_ZFER,PUESTO_TBJO,CLV_MODELO,
               TIPO_NOTIF,NEXT_PTO_TBJO,NEXT_CLV_MODEL,FECHA_NOTIF,HORA_NOTIF,LOTE_CORTE 
        from T_FOTOS_ORDENES_ACTIVAS_SAP_INTERMEDIA
        where NEXT_PTO_TBJO in ('01CORTE','02CNC','03SERIG','04SER_VT','05EMPAL','07RECORT')
        """
        tabla = SqlUtilities.get_database_productivity(query)
        return tabla
    
    def colocar_next_pto(self,calendario,t_next_pto):
        # Eliminar filas donde Puestodetrabajo sea "09IOX_E" y Horas < 26
        calendario = calendario.drop(
            calendario[
                (calendario["Puestodetrabajo"] == "09IOX_E") &
                (calendario["Horas"] < 26)
            ].index
        )
        # 1) Diagnóstico: mira los dtypes reales
        #print("calendario:", calendario["Orden"].dtype, calendario["KeyModel"].dtype)
        #print("t_next_pto:", t_next_pto["ORDEN"].dtype, t_next_pto["CLV_MODELO"].dtype)

        # 2) Normaliza las llaves
        #   2.1) Si Orden debe ser numérico (recomendado si no hay ceros a la izquierda):
        calendario["Orden"] = pd.to_numeric(calendario["Orden"], errors="coerce").astype("Int64")
        t_next_pto["ORDEN"]   = pd.to_numeric(t_next_pto["ORDEN"], errors="coerce").astype("Int64")

        #   2.2) Normaliza modelos como texto consistente (sin espacios y en mayúsculas)
        calendario["KeyModel"]   = calendario["KeyModel"].astype(str).str.strip().str.upper()
        t_next_pto["CLV_MODELO"] = t_next_pto["CLV_MODELO"].astype(str).str.strip().str.upper()

        # 3) (Opcional) Si t_next_pto puede traer duplicados por ORDEN+CLV_MODELO,
        #    decide una regla (última notificación, por ejemplo):
        # t_next_pto = (t_next_pto.sort_values(["FECHA_NOTIF","HORA_NOTIF"])
        #                         .drop_duplicates(subset=["ORDEN","CLV_MODELO"], keep="last"))

        # 4) Merge limpio trayendo solo lo necesario
        t_small = t_next_pto[["ORDEN","CLV_MODELO","NEXT_PTO_TBJO"]].rename(
            columns={"ORDEN":"Orden", "CLV_MODELO":"KeyModel"}
        )

        calendario = calendario.merge(
            t_small,
            on=["Orden","KeyModel"],
            how="left"
        )
        df_pto_actual = (
            calendario["Puestodetrabajo"]
            .value_counts()
            .reset_index()
            .rename(columns={"index": "Puestodetrabajo", "Puestodetrabajo": "cantidad"})
        )
        # Eliminar la fila donde cantidad == '16ACV'
        df_pto_actual = df_pto_actual[df_pto_actual["cantidad"] != "16ACV"]

        # Ordenar por la columna 'cantidad' en orden alfabético
        df_pto_actual = df_pto_actual.sort_values(by="cantidad").reset_index(drop=True)

        
        
        df_pto_next = (
            calendario["NEXT_PTO_TBJO"]
            .value_counts()
            .reset_index()
            .rename(columns={"index": "NEXT_PTO_TBJO", "NEXT_PTO_TBJO": "cantidad"})
        )

        
        return calendario, df_pto_actual, df_pto_next
    
    def text_alerta(self,calendario, df_pto_actual, df_pto_next):
        
        """
        Formato:
        🔴 puesto siguiente 05EMPAL: 11 órdenes
        de los cuales último registro
        02CNC: 3 órdenes
        11183289: 4 h, 11183242: 5 h, ...
        04SER_VT: 10 órdenes
        11179863: 5 h, ...
        """
        top5 = calendario.nlargest(5, 'Horas')
        texto2 = "Top 5 de ordenes con más horas quietas\n"
        for _, row in top5.iterrows():
            texto2 += f"{row['Orden']}: {row['Horas']} horas\n"
        # Detectar columnas de df_pto_next
        col_next = 'NEXT_PTO_TBJO' if 'NEXT_PTO_TBJO' in df_pto_next.columns else 'cantidad'
        col_count = 'count' if 'count' in df_pto_next.columns else None

        # Validación columnas requeridas en calendario
        requeridas = {'Orden', 'Puestodetrabajo', 'NEXT_PTO_TBJO', 'Horas'}
        faltantes = requeridas - set(calendario.columns)
        if faltantes:
            raise ValueError(f"Faltan columnas en calendario: {faltantes}")

        def fmt_horas(v):
            if pd.isna(v): 
                return "— h"
            v = float(v)
            return f"{int(v)} h" if v.is_integer() else f"{v:.1f} h"

        bloques = []
        df_pto_next = df_pto_next.nlargest(1, 'count')
        for _, row in df_pto_next.iterrows():
            
            next_pto = str(row[col_next])
            total_next = int(row[col_count]) if col_count and pd.notna(row[col_count]) \
                        else int((calendario['NEXT_PTO_TBJO'] == next_pto).sum())

            sub = calendario[calendario['NEXT_PTO_TBJO'] == next_pto].copy()
            bloques.append(f"   🔴 *Puesto siguiente {next_pto}: {total_next} órdenes*🔴 \n")

            if sub.empty:
                bloques.append("De los cuales último registro\n(sin registros en calendario)\n")
                continue

            bloques.append("De los cuales último registro:\n")

            # Conteo por Puestodetrabajo
            conteo = (
                sub.groupby('Puestodetrabajo', dropna=False)
                .size()
                .sort_values(ascending=False)
            )

            for pto, cnt in conteo.items():
                pto_str = "(vacío)" if (pto is None or (isinstance(pto, float) and np.isnan(pto))) else str(pto)
                bloques.append(f"*- {pto_str}: {int(cnt)} órdenes*\n")

                # Lista de todas las órdenes con horas
                sub_pto = sub[sub['Puestodetrabajo'] == pto][['Orden', 'Horas']].copy()
                sub_pto = sub_pto.sort_values('Horas', ascending=False)

                linea_detalle = ", ".join(
                    f"{int(o) if str(o).isdigit() else o}: {fmt_horas(h)}"
                    for o, h in sub_pto.itertuples(index=False)
                )
                if linea_detalle:
                    bloques.append(f"  {linea_detalle} \n")

            bloques.append("")  # separador
            
        texto = f"*🚧Piezas quietas  en BP: {len(calendario)} 🚧* \n"
        texto = texto +"\n"+ texto2 + "\n"+"\n".join(bloques).rstrip()

        return texto

    def enviar_whatsapp(self,mensaje):
        bot = BotWhatsapp(grupo="Gestores AGP")
        bot.enviar_mensaje(mensaje)

    def colocar_turno(self, calendario):
        # Asegura tipo datetime
        calendario['FechaRegistro'] = pd.to_datetime(calendario['FechaRegistro'], errors='coerce')

        # Turno = función aplicada a (FechaRegistro + 1 hora)
        calendario['Turno'] = (
            calendario['FechaRegistro']
            .add(pd.Timedelta(hours=1))
            .apply(lambda dt: self.obtener_timestamp_turno_actual(dt)[2])
        )
        return calendario
    def ejecutar(self):
        ahora = datetime.now()#- timedelta(hours=2.5)
        inicio, fin,turno = self.obtener_timestamp_turno_actual(ahora)
        calendario=self.obtener_datos_horas()
        #print("calendario:")
        #print(calendario)
        t_next_pto=self.obtener_next_pto()
        calendario, df_pto_actual, df_pto_next=self.colocar_next_pto(calendario,t_next_pto)
        #print(df_pto_actual)
        if not df_pto_actual.empty:
            df = df_pto_actual#.sort_values(by="count", ascending=False)

            mensaje = "⚠️ *Alarma: Piezas quietas detectadas mayor a 8 horas y en 09IOX_E mayor a 26 horas* ⚠️\n\n"
            for _, row in df.iterrows():
                if row["count"] > 0:  # solo mostramos si hay piezas quietas
                    mensaje += f"📍 {row['cantidad']}: {row['count']} piezas\n"

            #print(mensaje)
            #self.enviar_whatsapp(mensaje)
        # condición
        es_valido = (
            (inicio <= ahora <= inicio + timedelta(hours=1)) 
            #or (medio_turno <= ahora <= medio_turno + timedelta(hours=1))
        )
        
        if es_valido:
            self.enviar_whatsapp(mensaje)

        

     
