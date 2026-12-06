"""Listas de grupos unitarios (4 dígitos) del SINCO 2011 y del SINCO 2019, para saber qué versión usa cada trimestre de la ENOE.

SINCO 2011: insumos/sinco/mexico_sinco_tablas_comparativas.xlsx, hoja SINCO-CIUO (copia verificada contra el INEGI en
el proyecto /opt/carreras, bitácora 119 y 127). SINCO 2019: insumos/sinco/sinco_2019_inegi_702825198411.pdf, líneas
que empiezan con 4 dígitos y un nombre en las pp. 63-340 (estructura de la clasificación).
Uso: .venv/bin/python -I scripts/sinco_codigos.py   → salidas/sinco_codigos_2011_2019.json
"""
import json, os, re
import openpyxl, pypdf
AQ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
wb = openpyxl.load_workbook(os.path.join(AQ, 'insumos', 'sinco', 'mexico_sinco_tablas_comparativas.xlsx'), read_only=True)
s11 = set()
for r in wb['SINCO-CIUO'].iter_rows(values_only=True):
    v = [str(x).strip().removesuffix('.0') for x in r if x is not None]
    if v and re.fullmatch(r'\d{4}', v[0]):
        s11.add(v[0])
rd = pypdf.PdfReader(os.path.join(AQ, 'insumos', 'sinco', 'sinco_2019_inegi_702825198411.pdf'))
s19 = set()
for i in range(62, 340):
    for m in re.finditer(r'(?m)^\s*(\d{4})\s+[A-ZÁÉÍÓÚÑ]', rd.pages[i].extract_text() or ''):
        s19.add(m.group(1))
json.dump({'sinco2011': sorted(s11), 'sinco2019': sorted(s19)}, open(os.path.join(AQ, 'salidas', 'sinco_codigos_2011_2019.json'), 'w'))
print('SINCO 2011', len(s11), '· SINCO 2019', len(s19), '· sólo 2011', len(s11 - s19), '· sólo 2019', len(s19 - s11))
