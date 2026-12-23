# Fase 1: tabla de partidos y candado

`futbol.datos.cargar_desarrollo()` devuelve los **32.691 partidos** de 2006-07 a 2023-24, uno por fila.
Es la única puerta a los datos hasta la prueba final.

| liga | partidos | equipos en 20 temporadas | línea de córners | línea de tarjetas |
|---|---|---|---|---|
| Inglaterra | 6.840 | 44 | 10,5 | 3,5 |
| España | 6.840 | 41 | 9,5 | 5,5 |
| Italia | 6.839 | 44 | 10,5 | 4,5 |
| Alemania | 5.508 | 37 | 9,5 | 3,5 |
| Francia | 6.664 | 41 | 9,5 | 3,5 |

Son dos menos que en la fase 0: los dos partidos con resultado asignado (`docs/decisiones.md`, punto 4).
Goles usa la misma línea en todas: 2,5. Las secundarias están una arriba y una abajo.

## El candado

1. **No abre los archivos de prueba.** Una prueba vigila qué archivos se leen: 90, ninguno de 2024-25
   ni 2025-26.
2. **Corta por fecha** (30-jun-2024). Otra prueba mete un partido de agosto de 2024 en un archivo de
   desarrollo y comprueba que no sale.
3. **Verifica el SHA-256** de cada archivo contra `config/particion.json`. Un byte distinto detiene todo.
4. `cargar_prueba()` lanza un error hasta el prerregistro. `contar_prueba()` solo da filas y vacíos.

## Comprobaciones de la tabla

- Cada temporada es un todos contra todos completo, salvo tres casos conocidos: Francia 2019-20
  (terminada antes, 101 partidos menos) y los dos partidos excluidos. Con un equipo repetido bajo dos
  nombres, esto no cuadraría.
- Ningún equipo juega dos veces el mismo día y todas las fechas caen dentro de su temporada.
- Falta un solo dato: las tarjetas de Roma–Juventus (2-mar-2015).
- `config/` se genera con `python -m futbol.preparar`, que no sobrescribe: recalcula y avisa si algo
  no coincide.
