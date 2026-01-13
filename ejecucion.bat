@echo off
CALL C:\Users\smartapps\AppData\Local\anaconda3\Scripts\activate.bat SF_SeguimientoPiezas
python main.py  Piezas_quietas_BP
python main.py  Piezas_quietas_BB
exit /b 0