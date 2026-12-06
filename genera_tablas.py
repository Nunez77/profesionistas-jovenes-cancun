"""Tablas, datos de gráficas y cifras de prosa de `profesionistas-jovenes-cancun`, 5-dic-2026. Ninguna cifra se teclea.

INSUMOS (insumos/, verificados contra insumos/SHA256SUMS.txt antes de leerse; si no cuadran, aborta):
  anuies/anuies_<ciclo>_p1.json        consulta del anuario de la ANUIES, 2020-2021 a 2025-2026 (copias de
                                       /opt/carreras/raw/anuies del VPS; su sha256 del VPS en vps_sha256_anuies.txt).
  1_egresados_anuies_ciclo.csv,        egresados por región, nivel y sostenimiento, y por municipio; salidas de
  1b_egresados_anuies_municipio.csv    scripts/egresados_anuies.py. Aquí se recalculan del JSON y se cotejan.
  enoe/2b, 2f, 2g, 2h, 2i, 2j, 2k      ENOE, profesionistas de 25 a 34 años, Cancún (cd_a 41) y país: serie anual,
                                       recodificación a SINCO 2011, intervalos al 90 % con el diseño de la muestra,
                                       diferencias 2019-2026, serie de los trimestres 1 a 3 y mediana del ingreso con
                                       intervalo de Woodruff (scripts/enoe_*.py).

DECISIONES
  1. Riviera Maya = Playa del Carmen (Solidaridad en el INEGI; la ANUIES lo nombra Playa del Carmen), Puerto Morelos y
     Tulum; Cancún = Benito Juárez. Técnico superior y licenciatura = técnico superior, licenciatura universitaria y
     tecnológica, y licenciatura en educación normal.
  2. Desfase del anuario: el anuario de un ciclo cuenta a los egresados del ciclo anterior (cuestionario 911 de inicio
     de cursos). Las tablas rotulan por ciclo de egreso y dicen de qué anuario sale cada fila.
  3. ENOE: porcentajes, límites e ingresos tal como los dan los scripts (un decimal; pesos del tercer trimestre de
     2026). «País» = total nacional de la ENOE. Ocupaciones fuera de directivos y profesionistas = divisiones 3 a 9 del
     SINCO 2011 (serie entera recodificada); la variante sin la división 3 = divisiones 4 a 9, mismo denominador.
  4. Intervalos al 90 %: linealización de Taylor, conglomerado = UPM, un estrato por año; los de la mediana, Woodruff.
Uso: python3 -I genera_tablas.py   (escribe t*.tsv, g*.tsv y cifras_prosa.tsv junto al script)
"""
import csv, hashlib, json, os, re, sys
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
INS = os.path.join(AQUI, 'insumos')
SELLO = {}
for l in open(os.path.join(INS, 'SHA256SUMS.txt'), encoding='utf-8'):
    if l.strip() and not l.startswith('#'):
        h, n = l.rstrip('\n').split(None, 1)
        SELLO[n.strip().removeprefix('./')] = h
if any('__pycache__' in n for n in SELLO):
    sys.exit('ABORTA el sello de insumos lista __pycache__')


def ruta(nombre):
    p = os.path.join(INS, nombre)
    if SELLO.get(nombre) != hashlib.sha256(open(p, 'rb').read()).hexdigest():
        sys.exit(f'ABORTA sello: {nombre}')
    return p


def lee(nombre):
    return list(csv.DictReader(open(ruta(nombre), encoding='utf-8')))


def escribe(nombre, filas):
    with open(os.path.join(AQUI, nombre), 'w', encoding='utf-8', newline='') as f:
        csv.writer(f, delimiter='\t', lineterminator='\n').writerows(filas)


f0 = lambda x: f'{x:,.0f}'
CIFRAS = []
cifra = lambda k, v: CIFRAS.append((k, v)) or v


def pct1_exacto(a, b):
    """Porcentaje a un decimal del cociente exacto de enteros, mitad hacia arriba (a, b >= 0)."""
    num = 1000 * a                        # décimas de punto
    q, r = divmod(num, b)
    if 2 * r >= b:
        q += 1
    return f'{q // 10}.{q % 10}'


# ---------- ANUIES: egresados ----------
CICLOS = ['2020-2021', '2021-2022', '2022-2023', '2023-2024', '2024-2025', '2025-2026']
EGRESO = {c: f'{int(c[:4]) - 1}-{c[:4]}' for c in CICLOS}
REG = {'Riviera Maya': ['Playa del Carmen', 'Puerto Morelos', 'Tulum'], 'Cancún': ['Benito Juárez']}
NIV = ['TÉCNICO SUPERIOR', 'LICENCIATURA UNIVERSITARIA Y TECNOLÓGICA', 'LICENCIATURA EN EDUCACIÓN NORMAL']
ent = lambda v: int(str(v).replace(',', '') or 0)
vps = dict(reversed(l.split()) for l in open(ruta('anuies/vps_sha256_anuies.txt'), encoding='utf-8') if l.strip())
eg = defaultdict(int)          # (ciclo, municipio, sostenimiento) -> egresados
for c in CICLOS:
    n = f'anuies_{c}_p1.json'
    p = ruta(f'anuies/{n}')
    if vps.get(n) != SELLO[f'anuies/{n}']:
        sys.exit(f'ABORTA {n} no es la copia del VPS')
    d = json.load(open(p, encoding='utf-8'))
    if not d['ok'] or d['meta']['truncated'] or d['meta']['rowCount'] != len(d['rows']):
        sys.exit(f'ABORTA consulta incompleta: {n}')
    for r in d['rows']:
        if r['ENTIDAD'] == 'QUINTANA ROO' and r['NIVEL'] in NIV and r['MUNICIPIO_CORREGIDO'] in sum(REG.values(), []):
            eg[(c, r['MUNICIPIO_CORREGIDO'], r['SOSTENIMIENTO'])] += ent(r['E'])
if {k[2] for k in eg} != {'PÚBLICO', 'PARTICULAR'}:
    sys.exit(f'ABORTA sostenimientos inesperados: {sorted({k[2] for k in eg})}')
E = lambda c, mus, sos=None: sum(v for (cc, m, s), v in eg.items() if cc == c and m in mus and (sos is None or s == sos))

# cotejo contra las salidas del script del expediente
for r in lee('1_egresados_anuies_ciclo.csv'):
    sos = {'Pública': 'PÚBLICO', 'Privada': 'PARTICULAR', 'Total': None}[r['sostenimiento']]
    if r['sostenimiento'] == 'Total' and int(r['egresados']) != E(r['anuario_ciclo'], REG[r['region']]):
        sys.exit(f'ABORTA total de egresados no reproduce el insumo: {r}')
    if EGRESO[r['anuario_ciclo']] != r['ciclo_de_egreso']:
        sys.exit(f'ABORTA ciclo de egreso: {r}')
for r in lee('1b_egresados_anuies_municipio.csv'):
    m = 'Playa del Carmen' if r['municipio'] == 'Solidaridad' else r['municipio']
    if int(r['egresados_tsu_y_licenciatura']) != E(r['anuario_ciclo'], [m]):
        sys.exit(f'ABORTA egresados por municipio no reproducen el insumo: {r}')

RIV, CUN = REG['Riviera Maya'], REG['Cancún']
escribe('t1_egresados_ciclo.tsv',
        [['Ciclo de egreso', 'Anuario de la ANUIES', 'Riviera Maya', 'Cancún (Benito Juárez)']] +
        [[EGRESO[c], c, f0(E(c, RIV)), f0(E(c, CUN))] for c in CICLOS])
escribe('t2_egresados_riviera_municipio.tsv',
        [['Ciclo de egreso', 'Playa del Carmen', 'Puerto Morelos', 'Tulum', 'Riviera Maya']] +
        [[EGRESO[c]] + [f0(E(c, [m])) for m in RIV] + [f0(E(c, RIV))] for c in CICLOS])
escribe('t3_egresados_sostenimiento.tsv',
        [['Ciclo de egreso', 'Región', 'Pública', 'Privada', '% en privadas']] +
        [[EGRESO[c], reg, f0(E(c, ms, 'PÚBLICO')), f0(E(c, ms, 'PARTICULAR')),
          pct1_exacto(E(c, ms, 'PARTICULAR'), E(c, ms)) + ' %'] for reg, ms in REG.items() for c in CICLOS])
escribe('g1_egresados_riviera.tsv', [['Ciclo de egreso', 'Pública', 'Privada']] +
        [[EGRESO[c], f0(E(c, RIV, 'PÚBLICO')), f0(E(c, RIV, 'PARTICULAR'))] for c in CICLOS])
c0, c1 = CICLOS[0], CICLOS[-1]
for reg, ms, k in (('Riviera Maya', RIV, 'riv'), ('Cancún', CUN, 'cun')):
    cifra(f'{k}_egresados_{EGRESO[c0]}', f0(E(c0, ms)))
    cifra(f'{k}_egresados_{EGRESO[c1]}', f0(E(c1, ms)))
    cifra(f'{k}_egresados_var_pct', pct1_exacto(E(c1, ms) - E(c0, ms), E(c0, ms)) + ' %')
    cifra(f'{k}_egresados_6_ciclos', f0(sum(E(c, ms) for c in CICLOS)))
    cifra(f'{k}_egresados_min', f0(min(E(c, ms) for c in CICLOS)))
    cifra(f'{k}_egresados_max', f0(max(E(c, ms) for c in CICLOS)))
    cifra(f'{k}_pct_privada_{EGRESO[c0]}', pct1_exacto(E(c0, ms, 'PARTICULAR'), E(c0, ms)) + ' %')
    cifra(f'{k}_pct_privada_{EGRESO[c1]}', pct1_exacto(E(c1, ms, 'PARTICULAR'), E(c1, ms)) + ' %')
cifra('riv_pct_playa_6_ciclos', pct1_exacto(sum(E(c, ['Playa del Carmen']) for c in CICLOS), sum(E(c, RIV) for c in CICLOS)) + ' %')
cifra('riv_publica_max_ciclo', EGRESO[max(CICLOS, key=lambda c: E(c, RIV, 'PÚBLICO'))])
cifra('riv_publica_max', f0(max(E(c, RIV, 'PÚBLICO') for c in CICLOS)))
cifra('riv_publica_ultimo', f0(E(c1, RIV, 'PÚBLICO')))
cifra('riv_privada_primero', f0(E(c0, RIV, 'PARTICULAR')))
cifra('riv_privada_ultimo', f0(E(c1, RIV, 'PARTICULAR')))
cifra('riv_ciclos_crece', str(sum(E(b, RIV) > E(a, RIV) for a, b in zip(CICLOS, CICLOS[1:]))))

# ---------- ENOE ----------
h = lee('enoe/2h_intervalos_90_anual.csv')
H = {(r['anio'], r['area'], r['indicador']): r for r in h if r['conjunto'] == 'todos los trimestres'}
AN = sorted({r['anio'] for r in h})
if AN != [str(a) for a in range(2019, 2027)]:
    sys.exit(f'ABORTA años inesperados: {AN}')
trim = {a: H[(a, 'Cancún', 'desocupacion')]['trimestres'] for a in AN}
if trim['2020'] != '3' or trim['2026'] != '3' or any(trim[a] != '4' for a in AN if a not in ('2020', '2026')):
    sys.exit(f'ABORTA trimestres por año: {trim}')
# el indicador del intervalo es el de la serie anual entregada (2b) y el de la serie en SINCO 2011 (2f)
b = {(r['anio'], r['area']): r for r in lee('enoe/2b_enoe_profesionistas_25_34_anual.csv')}
f2 = {(r['anio'], r['area']): r for r in lee('enoe/2f_fuera_dir_prof_sinco2011_anual.csv')}
for a in AN:
    for ar in ('Cancún', 'Nacional'):
        x, y, z = b[(a, ar)], f2[(a, ar)], lambda i: H[(a, ar, i)]['pct']
        pares = [(x['tasa_desocupacion_pct'], z('desocupacion')), (x['tasa_informalidad_pct'], z('informalidad')),
                 (x['pct_ocupaciones_fuera_de_directivos_y_profesionistas'], z('fuera_dir_prof')),
                 (y['pct_fuera_dir_prof_sinco2011'], z('fuera_dir_prof')), (y['pct_fuera_dir_prof_aux_sinco2011'], z('fuera_dir_prof_sin_div3'))]
        if any(p != q for p, q in pares):
            sys.exit(f'ABORTA el intervalo no es del mismo indicador que la serie: {a} {ar} {pares}')
        if y['casos_division_cambia_al_recodificar'] != '0' or y['pct_fuera_dir_prof_original'] != y['pct_fuera_dir_prof_sinco2011']:
            sys.exit(f'ABORTA la recodificación cambia la división: {a} {ar}')
k2 = {(r['anio'], r['area']): r for r in lee('enoe/2k_ingreso_mediano_intervalo_90.csv') if r['conjunto'] == 'todos los trimestres'}
for a in AN:
    for ar in ('Cancún', 'Nacional'):
        if k2[(a, ar)]['mediana_real_2026t3'] != b[(a, ar)]['ingreso_mensual_mediano_real_2026t3']:
            sys.exit(f'ABORTA la mediana con intervalo no es la de la serie: {a} {ar}')
iv = lambda r: f'{r["li90"]} a {r["ls90"]}'
miles = lambda s: f0(int(s))

TAB = [(4, 'fuera_dir_prof', 'fuera_dir_prof', '% fuera de directivos y profesionistas'),
       (5, 'fuera_dir_prof_sin_div3', 'fuera_sin_div3', '% fuera, sin la división 3'),
       (6, 'informalidad', 'informalidad', '% en la informalidad'),
       (7, 'desocupacion', 'desocupacion', 'Tasa de desocupación (%)')]
for n, ind, nom, rot in TAB:
    escribe(f't{n}_{nom}.tsv',
            [['Año', 'Trimestres', 'Cancún', 'Cancún, intervalo al 90 %', 'Casos en Cancún', 'País', 'País, intervalo al 90 %']] +
            [[a, trim[a], H[(a, 'Cancún', ind)]['pct'], iv(H[(a, 'Cancún', ind)]), miles(H[(a, 'Cancún', ind)]['casos']),
              H[(a, 'Nacional', ind)]['pct'], iv(H[(a, 'Nacional', ind)])] for a in AN])
    for a in AN:
        for ar, k in (('Cancún', 'cun'), ('Nacional', 'pais')):
            r = H[(a, ar, ind)]
            cifra(f'{k}_{nom}_{a}', r['pct'])
            cifra(f'{k}_{nom}_{a}_li90', r['li90'])
            cifra(f'{k}_{nom}_{a}_ls90', r['ls90'])
escribe('t8_ingreso_mediano.tsv',
        [['Año', 'Trimestres', 'Cancún', 'Cancún, intervalo al 90 %', 'Casos con ingreso en Cancún', 'País', 'País, intervalo al 90 %']] +
        [[a, trim[a], miles(k2[(a, 'Cancún')]['mediana_real_2026t3']), f'{miles(k2[(a, "Cancún")]["li90"])} a {miles(k2[(a, "Cancún")]["ls90"])}',
          miles(k2[(a, 'Cancún')]['casos_con_ingreso']), miles(k2[(a, 'Nacional')]['mediana_real_2026t3']),
          f'{miles(k2[(a, "Nacional")]["li90"])} a {miles(k2[(a, "Nacional")]["ls90"])}'] for a in AN])
for a in AN:
    for ar, k in (('Cancún', 'cun'), ('Nacional', 'pais')):
        cifra(f'{k}_ingreso_{a}', miles(k2[(a, ar)]['mediana_real_2026t3']))
        cifra(f'{k}_ingreso_{a}_li90', miles(k2[(a, ar)]['li90']))
        cifra(f'{k}_ingreso_{a}_ls90', miles(k2[(a, ar)]['ls90']))

# diferencias 2019-2026 en Cancún, con los dos conjuntos de trimestres
NOMI = {'fuera_dir_prof': 'Fuera de directivos y profesionistas', 'fuera_dir_prof_sin_div3': 'Fuera, sin la división 3',
        'informalidad': 'Informalidad', 'desocupacion': 'Desocupación'}
di = lee('enoe/2i_diferencia_2019_2026.csv')
t9 = [['Indicador', 'Trimestres de 2019', '2019', '2026', 'Diferencia (puntos)', 'Intervalo al 90 %', 'El intervalo deja fuera el cero']]
for r in di:
    if r['area'] != 'Cancún':
        continue
    lo, hi = float(r['li90']), float(r['ls90'])
    fuera = (lo > 0 or hi < 0)
    if fuera != (r['cero_fuera_del_intervalo'] == 'True'):
        sys.exit(f'ABORTA cero dentro o fuera no cuadra: {r}')
    t9.append([NOMI[r['indicador']], {'todos los trimestres': '1 a 4', 'trimestres 1 a 3': '1 a 3'}[r['conjunto']],
               r['pct_2019'], r['pct_2026'], r['diferencia_pp'], f'{r["li90"]} a {r["ls90"]}', 'Sí' if fuera else 'No'])
    sfx = '' if r['conjunto'] == 'todos los trimestres' else '_t1t3'
    cifra(f'dif_{r["indicador"]}{sfx}', r['diferencia_pp'].lstrip('-'))
    cifra(f'dif_{r["indicador"]}{sfx}_li90', r['li90'].lstrip('-'))
    cifra(f'dif_{r["indicador"]}{sfx}_ls90', r['ls90'].lstrip('-'))
    cifra(f'pct2019_{r["indicador"]}{sfx}', r['pct_2019'])
escribe('t9_diferencia_2019_2026_cancun.tsv', t9)
dd = {(r['conjunto'], r['indicador']): r for r in di if r['area'] == 'Cancún'}
if dd[('todos los trimestres', 'desocupacion')]['cero_fuera_del_intervalo'] != 'False':
    sys.exit('ABORTA la diferencia de desocupación dejó de incluir el cero: revisar la redacción de nivel')

escribe('g2_fuera_dir_prof.tsv', [['Año', 'Cancún', 'País']] +
        [[a, H[(a, 'Cancún', 'fuera_dir_prof')]['pct'], H[(a, 'Nacional', 'fuera_dir_prof')]['pct']] for a in AN])

# casos, diseño y SINCO, para Método
cifra('cun_casos_ocupados_2026', miles(H[('2026', 'Cancún', 'fuera_dir_prof')]['casos']))
cifra('cun_casos_pea_2026', miles(H[('2026', 'Cancún', 'desocupacion')]['casos']))
cifra('cun_casos_ocupados_2019', miles(H[('2019', 'Cancún', 'fuera_dir_prof')]['casos']))
cifra('cun_upm_2026', H[('2026', 'Cancún', 'fuera_dir_prof')]['upm'])
cifra('cun_upm_2019', H[('2019', 'Cancún', 'fuera_dir_prof')]['upm'])
dfs = [float(r['deff']) for r in h if r['area'] == 'Cancún' and r['conjunto'] == 'todos los trimestres']
cifra('cun_deff_min', f'{min(dfs):.1f}')
cifra('cun_deff_max', f'{max(dfs):.1f}')
g = lee('enoe/2g_sinco_version_por_trimestre.csv')
cifra('trimestres_enoe', str(len(g)))
primero19 = min(r['periodo'] for r in g if r['version_que_se_supone'] == 'SINCO 2019')
cifra('sinco2019_desde', primero19)
if any(int(r['casos_codigo_solo_en_sinco2019']) for r in g if r['periodo'] < primero19):
    sys.exit('ABORTA hay códigos del SINCO 2019 antes del cambio')
if any(int(r['casos_division_distinta_tras_recodificar']) for r in g):
    sys.exit('ABORTA la recodificación cambia la división de algún caso')
rec = [int(r['casos_codigo_recodificado_distinto']) for r in g if r['periodo'] >= primero19]
cifra('sinco_recodificados_min', f0(min(rec)))
cifra('sinco_recodificados_max', f0(max(rec)))
j = {(r['anio'], r['area']): r for r in lee('enoe/2j_serie_anual_t1_t3.csv')}
cifra('cun_fuera_2019_t1t3', j[('2019', 'Cancún')]['pct_ocupaciones_fuera_de_directivos_y_profesionistas'])
if j[('2019', 'Cancún')]['pct_ocupaciones_fuera_de_directivos_y_profesionistas'] != dd[('trimestres 1 a 3', 'fuera_dir_prof')]['pct_2019']:
    sys.exit('ABORTA la serie de trimestres 1 a 3 no es la de la diferencia')
cifra('cun_poblacion_25_34_prof_2026', f0(int(b[('2026', 'Cancún')]['poblacion'])))
cifra('cun_casos_poblacion_2026', f0(int(b[('2026', 'Cancún')]['casos_poblacion'])))

escribe('cifras_prosa.tsv', [['clave', 'valor']] + CIFRAS)
TABLAS = sorted(f for f in os.listdir(AQUI) if re.match(r't\d+_.*\.tsv$', f))
print('tablas:', TABLAS)
print(f'cifras de prosa: {len(CIFRAS)}')
