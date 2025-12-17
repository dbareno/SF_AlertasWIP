@echo off
CALL C:\Users\mvargas\AppData\Local\anaconda3\Scripts\activate.bat Eficiencia_CNC
python main.py  Piezas_quietas_BP
python main.py  Piezas_quietas_BB
exit /b 0