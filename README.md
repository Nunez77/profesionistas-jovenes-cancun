# Profesionistas jóvenes en Cancún y egresados de la Riviera Maya

Datos y código de las tablas de la pieza del Riviera Maya Economic Pulse sobre profesionistas de 25 a 34 años en
Cancún (ENOE del INEGI, 2019 a septiembre de 2026, con intervalos al 90 %) y egresados de técnico superior y licenciatura
en la Riviera Maya (Playa del Carmen, Puerto Morelos y Tulum) y Cancún (anuario de la ANUIES).

## Qué hay aquí

```
genera_tablas.py   Genera las tablas, los datos de las dos gráficas y las cifras de prosa desde insumos/,
                   verificando el sello de cada insumo antes de leerlo
insumos/           Consulta del anuario de la ANUIES (JSON, 2020-2021 a 2025-2026), salidas del cálculo sobre
                   los microdatos de la ENOE y los scripts que las producen (insumos/scripts), sellados
                   (SHA256SUMS.txt) el 5 de diciembre de 2026
data/              Las tablas de la pieza en CSV (t1 a t9), las gráficas (g1, g2) y cifras_prosa.csv
```

| Archivo | Contenido |
|---|---|
| `t1_egresados_ciclo.csv` | Egresados por ciclo de egreso y anuario, Riviera Maya y Cancún |
| `t2_egresados_riviera_municipio.csv` | Egresados por municipio de la Riviera Maya |
| `t3_egresados_sostenimiento.csv` | Egresados de instituciones públicas y privadas, y % en privadas |
| `t4_fuera_dir_prof.csv` | % de ocupados en ocupaciones fuera de directivos y profesionistas (SINCO 2011, divisiones 3 a 9), Cancún y país, por año, con intervalo al 90 % |
| `t5_fuera_sin_div3.csv` | Lo mismo sin la división 3 (divisiones 4 a 9, mismo denominador) |
| `t6_informalidad.csv` | Tasa de informalidad laboral |
| `t7_desocupacion.csv` | Tasa de desocupación |
| `t8_ingreso_mediano.csv` | Ingreso mensual mediano en pesos del tercer trimestre de 2026, intervalo de Woodruff |
| `t9_diferencia_2019_2026_cancun.csv` | Diferencias 2019-2026 en Cancún, con 2019 completo y con sus trimestres 1 a 3 |
| `g1_egresados_riviera.csv`, `g2_fuera_dir_prof.csv` | Datos de las dos gráficas |

## Reproducir

```sh
cd insumos && shasum -a 256 -c SHA256SUMS.txt && cd ..
python3 -I genera_tablas.py     # escribe t*.tsv, g*.tsv y cifras_prosa.tsv junto al script
```

Los TSV que escribe el script son, celda por celda, los CSV de `data/`. Los microdatos de la ENOE no están aquí (son
públicos en el sitio del INEGI); `insumos/enoe/sello_microdatos_y_tablas_inegi.txt` fija el sha256 de cada archivo usado,
y `insumos/scripts/` tiene el código que produce las salidas de `insumos/enoe/` a partir de ellos.

## Notas de método

- **Desfase del anuario.** El anuario de un ciclo cuenta a los egresados del ciclo anterior (cuestionario 911 de inicio
  de cursos de la SEP; `insumos/documentacion`). Las tablas rotulan por ciclo de egreso.
- **Universos distintos.** La ANUIES cuenta egresados en el municipio de la escuela, con técnico superior; la ENOE, a
  residentes de Cancún con licenciatura, maestría o doctorado. La ENOE no es representativa de la Riviera Maya.
- **SINCO.** La ENOE usa el SINCO 2011 hasta 2021T2 y el SINCO 2019 desde 2021T3. La serie se recodificó entera al SINCO
  2011 con la tabla de equivalencia del INEGI; ningún caso cambia de división.
- **Intervalos al 90 %.** Linealización de Taylor de cada razón, conglomerado = UPM, un estrato por UPM y año (el de su
  último trimestre, porque el INEGI renumeró los estratos entre 2024 y 2026), dominio como subpoblación, t con los grados
  de libertad del diseño. La mediana, con el método de Woodruff. La diferencia 2019-2026, como muestras independientes.
- 2020 no tiene ENOE en el segundo trimestre; 2026 llega al tercero.

## Licencias

Código: MIT (`LICENSE`). Datos: CC BY 4.0 (`LICENSE-DATA`).
