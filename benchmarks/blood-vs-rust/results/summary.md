## Búsqueda (ms): mediana (mínimo–máximo)

| Prueba | bgrep 0.1.9 | ripgrep 16.0.0 | ripgrep 14.1.1 | Ganador bgrep vs rg 16 | Coincidencias | Paridad |
|---|---:|---:|---:|---|---:|---|
| startup | 1.22 (1.12–1.66) | 2.01 (1.90–2.25) | 2.06 (2.02–2.23) | bgrep 1.65× | 1 | OK |
| 50mb_1t | 14.02 (13.29–14.65) | 11.39 (10.90–19.02) | 11.50 (10.71–12.43) | ripgrep 16 1.23× | 4476 | OK |
| 50mb_default | 5.71 (5.57–6.69) | 10.81 (10.61–12.29) | 10.87 (10.52–13.38) | bgrep 1.89× | 4476 | OK |
| 500mb_1t | 135.50 (133.01–147.16) | 116.69 (115.49–126.29) | 115.98 (113.79–117.19) | ripgrep 16 1.16× | 44760 | OK |
| 500mb_default | 51.71 (46.16–59.88) | 115.09 (113.14–148.25) | 115.48 (113.17–117.30) | bgrep 2.23× | 44760 | OK |
| dir_50mb_1t | 12.73 (12.35–14.34) | 14.25 (12.51–19.36) | 13.31 (12.66–14.92) | bgrep 1.12× | 4476 | OK |
| dir_50mb_default | 11.88 (11.61–12.65) | 6.22 (6.07–6.62) | 6.47 (6.06–6.73) | ripgrep 16 1.91× | 4476 | OK |
| dir_500mb_1t | 130.64 (128.81–137.63) | 123.65 (122.39–133.72) | 127.05 (122.79–129.98) | ripgrep 16 1.06× | 44760 | OK |
| dir_500mb_default | 84.76 (83.63–91.94) | 24.94 (23.07–25.91) | 23.82 (22.66–25.96) | ripgrep 16 3.40× | 44760 | OK |

## Compilación (ms): mediana (mínimo–máximo)

| Prueba | Blood | Rust predeterminado | Rust CARGO_INCREMENTAL=1 |
|---|---:|---:|---:|
| cold_check | 623.79 (600.07–859.06) | 1055.76 (1022.85–1098.44) | — |
| warm_check | 52.43 (50.94–57.05) | 327.82 (309.52–480.41) | — |
| cold_release | 2820.12 (2717.14–3178.61) | 2150.16 (2117.25–2201.59) | 2296.80 (2278.39–2409.61) |
| warm_release | 1002.74 (981.84–1062.07) | 2137.15 (2095.86–2186.22) | 861.01 (838.67–862.97) |

## SHA-256 de salidas ordenadas

- startup: 1 líneas; d166602007394ac049d2f866df6ef33f4441a2f4985e94e32a72095cec7bd036
- 50mb_1t: 4476 líneas; 6226fc3afd79cfd1a022128baadd769aa5c3a8149a8b7c68d4326e45d8565f87
- 50mb_default: 4476 líneas; 6226fc3afd79cfd1a022128baadd769aa5c3a8149a8b7c68d4326e45d8565f87
- 500mb_1t: 44760 líneas; e61b4d078d3543ec204685f5931afc81273a0c7b225dc58bd438924ba93c6dd9
- 500mb_default: 44760 líneas; e61b4d078d3543ec204685f5931afc81273a0c7b225dc58bd438924ba93c6dd9
- dir_50mb_1t: 4476 líneas; 6226fc3afd79cfd1a022128baadd769aa5c3a8149a8b7c68d4326e45d8565f87
- dir_50mb_default: 4476 líneas; 6226fc3afd79cfd1a022128baadd769aa5c3a8149a8b7c68d4326e45d8565f87
- dir_500mb_1t: 44760 líneas; e61b4d078d3543ec204685f5931afc81273a0c7b225dc58bd438924ba93c6dd9
- dir_500mb_default: 44760 líneas; e61b4d078d3543ec204685f5931afc81273a0c7b225dc58bd438924ba93c6dd9

## Verificación de programas compilados

- {"run": 1, "check_edited_outputs": {"blood": "11892525725819929571", "rust": "11892525725819929571"}, "ok": true}
- {"run": 1, "cold_outputs": {"blood": "11771663911923826252", "rust": "11771663911923826252", "rust_incremental": "11771663911923826252"}, "edited_outputs": {"blood": "11892525725819929571", "rust": "11892525725819929571", "rust_incremental": "11892525725819929571"}, "ok": true}
- {"run": 2, "check_edited_outputs": {"blood": "9682359205607045300", "rust": "9682359205607045300"}, "ok": true}
- {"run": 2, "cold_outputs": {"blood": "11771663911923826252", "rust_incremental": "11771663911923826252", "rust": "11771663911923826252"}, "edited_outputs": {"blood": "9682359205607045300", "rust_incremental": "9682359205607045300", "rust": "9682359205607045300"}, "ok": true}
- {"run": 3, "check_edited_outputs": {"blood": "9234267389105286989", "rust": "9234267389105286989"}, "ok": true}
- {"run": 3, "cold_outputs": {"rust_incremental": "11771663911923826252", "blood": "11771663911923826252", "rust": "11771663911923826252"}, "edited_outputs": {"rust_incremental": "9234267389105286989", "blood": "9234267389105286989", "rust": "9234267389105286989"}, "ok": true}
- {"run": 4, "check_edited_outputs": {"blood": "14209086832018630509", "rust": "14209086832018630509"}, "ok": true}
- {"run": 4, "cold_outputs": {"rust_incremental": "11771663911923826252", "rust": "11771663911923826252", "blood": "11771663911923826252"}, "edited_outputs": {"rust_incremental": "14209086832018630509", "rust": "14209086832018630509", "blood": "14209086832018630509"}, "ok": true}
- {"run": 5, "check_edited_outputs": {"blood": "12735171913841624452", "rust": "12735171913841624452"}, "ok": true}
- {"run": 5, "cold_outputs": {"rust": "11771663911923826252", "rust_incremental": "11771663911923826252", "blood": "11771663911923826252"}, "edited_outputs": {"rust": "12735171913841624452", "rust_incremental": "12735171913841624452", "blood": "12735171913841624452"}, "ok": true}
