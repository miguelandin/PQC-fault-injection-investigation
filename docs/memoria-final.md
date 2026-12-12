# Inyección de fallos sobre la verificación de firmas post-cuánticas en emulación y diseño de contramedidas de software: el caso de ML-DSA-44 en pqm4

**Autor:** Miguel Cabrera Landín
**Asignatura:** Técnicas y Metodologías de Investigación en Ciberseguridad
**Entrega:** memoria final, diciembre de 2026
**Repositorio:** https://github.com/miguelandin/PQC-fault-injection-investigation

---

## Resumen

La migración a la criptografía post-cuántica lleva la verificación de firmas ML-DSA (FIPS 204) a microcontroladores que actúan como raíz de confianza en el arranque seguro y en las actualizaciones de firmware. Este trabajo estudia si esa verificación resiste un único fallo inyectado durante su ejecución y qué contramedidas de software lo impiden. Para ello se construyó un entorno de inyección de fallos determinista, basado en QEMU (máquina `mps2-an386`, Cortex-M4) y controlado desde GDB, y se atacó la función de verificación de ML-DSA-44 de la librería `pqm4` con tres modelos de fallo: el salto de instrucción, aplicado una a una sobre todas las instrucciones de la función, la inversión de cada salto condicional y la corrupción del valor de retorno. En la implementación sin modificar, un solo fallo basta para que se acepte una firma alterada: saltar la instrucción que fija el rechazo, forzar a cero el valor de retorno o desviar un puntero para que la función lea el desafío válido que dejó en la pila una verificación anterior. Una comparación endurecida elimina todos los puntos explotables dentro de la función con un sobrecoste de un 0,05 % en tiempo y de 192 bytes de código, y una doble verificación en el llamador neutraliza además el fallo sobre el valor de retorno a cambio de duplicar el tiempo de verificación. Dos versiones intermedias de la contramedida, correctas a nivel de código fuente, introdujeron puntos explotables nuevos que solo aparecieron al atacar el binario: las contramedidas tienen que validarse sobre el binario final. Los resultados se reproducen con gcc 13.2 y 16.2 en dos equipos distintos.

**Palabras clave:** ML-DSA, Dilithium, criptografía post-cuántica, inyección de fallos, Cortex-M4, QEMU, contramedidas de software, arranque seguro.

---

## Índice

1. Introducción: descripción y objetivos de la investigación
2. Estado del arte
3. Metodología
4. Desarrollo y resultados
5. Problemas encontrados y soluciones
6. Discusión de los resultados
7. Impacto organizacional
8. Consideraciones éticas y divulgación
9. Conclusiones y trabajo futuro
10. Uso de IA
- Referencias
- Anexos

---

## 1. Introducción: descripción y objetivos de la investigación

### 1.1 Motivación

Un ordenador cuántico suficientemente grande rompería los esquemas de firma que hoy protegen el software y el firmware (RSA y las curvas elípticas). Para anticiparse, NIST publicó en agosto de 2024 el estándar FIPS 204, que define ML-DSA, un esquema de firma basado en retículos derivado de CRYSTALS-Dilithium [1]. La migración ya ha llegado a componentes de raíz de confianza, como los de OpenTitan o Caliptra 2.0, que verifican la firma del firmware antes de ejecutarlo [2].

La seguridad matemática de un esquema no garantiza la de su implementación. Un atacante con acceso físico puede perturbar un microcontrolador mientras ejecuta código (bajando el voltaje durante unos nanosegundos, alterando el reloj o aplicando un pulso electromagnético o láser) para que la CPU se salte una instrucción o calcule un valor erróneo [3], [4], [5]. La verificación de una firma es especialmente sensible a estos ataques porque termina en una decisión binaria: aceptar o rechazar. Si un fallo invierte esa decisión, el dispositivo ejecuta código que nadie ha firmado, sin que el atacante necesite la clave privada ni romper el algoritmo [6], [7]. Garipay demostró en 2025 este tipo de ataque sobre hardware real, con implementaciones de la librería `pqm4` [2].

Investigar estos ataques sobre hardware físico es caro y poco reproducible: exige equipo especializado, calibrar la temporización del fallo y repetir miles de intentos, con resultados que varían de una placa a otra. Este trabajo plantea otra vía: reproducir los fallos en un emulador, de forma determinista, para localizar con exactitud qué instrucciones son explotables, y usar el mismo entorno para diseñar contramedidas y comprobar que funcionan.

### 1.2 Pregunta de investigación e hipótesis

**Pregunta.** ¿Es la verificación de firmas post-cuánticas sobre arquitecturas embebidas (ARM Cortex-M4) vulnerable a la inyección de fallos durante el cálculo crítico, y qué contramedidas a nivel de código C neutralizan ese riesgo con un coste de rendimiento asumible?

**Hipótesis.** La robustez algorítmica de un esquema post-cuántico no garantiza la robustez de su implementación: un único fallo (un salto de instrucción o la alteración de un registro) en el punto de verificación puede llevar a aceptar una firma inválida, con independencia de la fortaleza matemática del esquema.

### 1.3 Objetivos iniciales

- **O1.** Desplegar una implementación de referencia de ML-DSA (Dilithium) sobre firmware *bare-metal* que se ejecute en un Cortex-M4 emulado.
- **O2.** Construir un *harness* de inyección de fallos determinista y reproducible (QEMU + GDB) capaz de forzar un fallo en una instrucción concreta de la verificación.
- **O3.** Caracterizar el modelo de fallo explotable: qué instrucciones o registros, al alterarse, provocan la aceptación de una firma inválida, y con qué frecuencia.
- **O4.** Diseñar e implementar contramedidas de software y medir su eficacia comparando la tasa de éxito del ataque antes y después.
- **O5.** Cuantificar el coste de cada contramedida en tiempo de ejecución y tamaño de código.
- **O6 (opcional).** Validar uno de los fallos sobre hardware físico (STM32F407) mediante inyección por voltaje.

### 1.4 Alcance

**Dentro del alcance:** la implementación en C y ensamblador de ML-DSA-44 de `pqm4` optimizada para Cortex-M4 (`crypto_sign/ml-dsa-44/m4f`), y su resistencia a un único fallo inyectado durante la verificación de una firma.

**Fuera del alcance:** los ataques matemáticos al algoritmo; los ataques de canal lateral (análisis de consumo o electromagnético); los ataques de fallo contra la generación de firmas para recuperar la clave; otros esquemas de firma (SPHINCS+, XMSS); y, finalmente, la validación física (O6), que se pospone a trabajo futuro (apartado 9.3).

### 1.5 Evolución de la investigación: cambios y motivos

La investigación cambió varias veces de enfoque. La tabla 1 resume cada cambio y su motivo.

*Tabla 1. Cambios a lo largo de la investigación.*

| Momento | Cambio | Motivo |
|---|---|---|
| 1.ª entrega (7 nov.) | Se pasa de la inyección física por voltaje con un montaje casero (*crowbar* + Raspberry Pi Pico) a la **emulación determinista QEMU + GDB**. | El montaje casero tiene un *jitter* elevado frente a una ventana explotable de nanosegundos: produce muchos reinicios y pocos fallos útiles, con alto riesgo de agotar el calendario sin resultados. La emulación da determinismo, reproducibilidad y coste cero, y desacopla el valor del trabajo de que el ataque físico funcione. |
| 7 nov. | El alcance se reduce a **Dilithium/ML-DSA**; se descartan SPHINCS+ y XMSS. | Abarcar tres esquemas en el plazo disponible impedía profundizar en ninguno. |
| 9 nov. | El *harness* de la Fase 0 pasa a leer el veredicto de un **registro mediante GDB** en lugar de la salida de texto de QEMU. | La salida de texto era frágil con un depurador conectado y daba lecturas erróneas en la máquina del autor (problema P3). |
| Entrega intermedia (10 nov.) | Se entrega el mecanismo validado sobre un **objetivo de control**, no sobre Dilithium. | ML-DSA aún no estaba integrado; se priorizó una base reproducible. |
| 5 dic. | Se replanifica con un **intento acotado en el tiempo** sobre ML-DSA real (6–8 dic., con hora de corte) y se aparta temporalmente el endurecimiento. | El núcleo técnico llevaba parado desde el 9 de noviembre y quedaban diez días; se quiso asegurar que la memoria fuera defendible tanto si el ataque real salía como si no. |
| 7 dic. | El ataque funciona sobre **ML-DSA-44 real**. Se usa la plataforma `mps2-an386` que ya trae `pqm4` en lugar del `startup.c`/`link.ld` de la Fase 0. | La plataforma nativa evitó portar la librería y su capa de abstracción de hardware. El argumento de transferencia desde el objetivo de control deja de ser necesario. |
| 10 dic. | Se **recupera el endurecimiento** (O4, O5) con un límite de tiempo, se añade el modelo de **inversión de salto** y el coste se mide con QEMU `-icount` en lugar de en ciclos. | Era el objetivo defensivo de la propuesta y había margen para abordarlo. QEMU no simula ciclos reales de un Cortex-M4, pero en modo `-icount` da una medida determinista y proporcional a las instrucciones ejecutadas. |
| 11 dic. | Se corrige el barrido para que incluya la última instrucción de cada función, se repite la campaña completa y se añaden pruebas de **robustez** (otros mensajes y bytes alterados) y un barrido de la **decisión del llamador**. | Revisión de las evidencias antes de redactar esta memoria (problemas P9 y P12). |
| Final | La validación física (O6) pasa a **trabajo futuro**. | No hubo tiempo ni se adquirió el hardware. |

### 1.6 Organización del documento

El apartado 2 sitúa el trabajo frente a las investigaciones previas. El apartado 3 describe la metodología con detalle suficiente para reproducirla y el apartado 4 presenta los resultados de cada fase con sus evidencias. El apartado 5 recoge los problemas encontrados y cómo se resolvieron, y el 6 discute qué significan los resultados, su validez y sus limitaciones. Los apartados 7 y 8 tratan el impacto para una organización y las consideraciones éticas y de divulgación. El apartado 9 recoge las conclusiones y el trabajo futuro, y el 10 el uso de IA.

---

## 2. Estado del arte

### 2.1 Ataques de fallo sobre firmas basadas en retículos

La sensibilidad de las firmas basadas en retículos a la inyección de fallos se conoce desde antes de la estandarización. Bindel, Buchmann y Krämer analizaron BLISS, ring-TESLA y GLP y mostraron, entre otros resultados, que anular el desafío *c* o saltar las comprobaciones de la verificación permite aceptar firmas inválidas sin conocer la clave secreta [6].

La primera línea práctica sobre `pqm4` la abrieron Ravi et al., que con inyección electromagnética y el modelo de salto de instrucción en un Cortex-M4 atacaron Kyber, NewHope, Frodo y Dilithium con muy pocos fallos [3]. Groot Bruinderink y Pessl [8] y Ravi et al. [9] explotaron el determinismo de la firma de Dilithium para recuperar la clave. Más recientemente, Kelassery Valsaraj y Ravi han señalado en ML-KEM y ML-DSA un punto único de fallo en el puntero a la semilla aleatoria del muestreo, lo han validado con inyección láser sobre un STM32H7 y han encontrado el mismo estilo de implementación en `pqm4`, liboqs, PQClean y wolfSSL [10]. Estos trabajos se centran en la generación de claves y en la firma.

La verificación recibió menos atención hasta Calle Viera, Berzati y Heydemann [7]. Explican que los ataques a la verificación suelen apuntar a la comparación final, que en los dispositivos seguros se implementa con cuidado, y por eso estudian la parte algebraica: analizan la verificación en C de Dilithium con modelos de salto, inversión de test, aleatorización y puesta a cero, y proponen falsificar firmas sin la clave secreta atacando el cálculo de *c*·*t*₁·2ᵈ. Validan sus escenarios a nivel algorítmico, con versiones modificadas de Dilithium en Python y no sobre un binario concreto, y proponen contramedidas.

Garipay llevó esta línea a hardware real: con fallos de voltaje sobre microcontroladores Cortex-M (STM32F417) que ejecutaban `pqm4`, XMSS y SPHINCS+, consiguió que la verificación aceptara firmas falsificadas; en Dilithium, omitiendo el cálculo de *c*·*t*₁·2ᵈ, y en las firmas basadas en *hash*, saltando pasos del *checksum* de WOTS+ [2].

### 2.2 Contexto: la migración a ML-DSA

FIPS 204 se publicó el 13 de agosto de 2024 [1]. La migración ya ha llegado a funciones de raíz de confianza como el arranque seguro, donde la verificación de firma es la única barrera entre un firmware legítimo y uno manipulado [2]. Aumasson sitúa la llegada de un ordenador cuántico capaz de romper la criptografía actual hacia 2040, pero recuerda que el riesgo obliga a migrar ya [11]. Eso implica desplegar implementaciones nuevas, todavía poco auditadas frente a ataques físicos.

La plataforma de referencia para ML-DSA en Cortex-M4 es `pqm4` [12], un marco de pruebas y *benchmarking*, no una librería endurecida. Sus mantenedores anuncian en el propio repositorio que ha dejado de mantenerse, que se archivará a partir de enero de 2027 y que, para implementaciones mantenidas, recomiendan `mldsa-native` [13].

### 2.3 Emulación para la evaluación de fallos

Simular fallos en un emulador no es nuevo. ARCHIE es un marco de código abierto basado en QEMU que simula fallos transitorios y permanentes en instrucciones, RAM, flash y registros, independiente de la arquitectura [14]. Su motivación es la misma que la de este trabajo: la inyección física exige mucha preparación e inspección manual del código ensamblador.

### 2.4 Hueco y aportación de este trabajo

El trabajo previo sobre la verificación de ML-DSA es analítico y validado a nivel algorítmico [7], o exige equipamiento físico y una calibración no determinista [2]. Existen herramientas genéricas de emulación de fallos [14], pero no se ha encontrado publicada su aplicación a la verificación de ML-DSA de `pqm4`, ni una evaluación de contramedidas sobre su binario.

Las aportaciones de este trabajo son cuatro:

1. Un *harness* determinista QEMU + GDB, de coste cero, aplicado al binario real de la verificación de ML-DSA-44 (`pqm4`, `m4f`), con barrido completo de la función y reproducido con dos compiladores (gcc 13.2 y 16.2) en dos equipos.
2. La evidencia empírica de que en `pqm4` la comparación final no está protegida: un solo fallo en el punto de decisión basta para aceptar una firma alterada. Calle Viera et al. asumen que esa comparación se protege en los dispositivos seguros [7]; el código de referencia no lo hace.
3. Un punto explotable que depende del escenario y que no se ha encontrado descrito en las referencias revisadas: saltar una instrucción antes de leer el desafío de la firma hace que la función lea un desafío válido que dejó en la pila la verificación anterior.
4. Unas contramedidas de software evaluadas sobre el binario, con su coste medido, y la constatación de que dos versiones correctas en el código fuente introducían puntos explotables nuevos en el binario.

Como límite, el punto explotado es la comprobación final y no el escenario algebraico de *c*·*t*₁·2ᵈ de [7] y [2]: este trabajo no reproduce ese ataque.

*Tabla 2. Trabajo previo frente a este trabajo.*

| Trabajo | Plataforma | Medio del fallo | Fase o punto atacado | Coste | Reproducibilidad | Resultado |
|---|---|---|---|---|---|---|
| Ravi et al. [3] | Cortex-M4 físico (`pqm4`) | Electromagnético, salto de instrucción | Generación de claves y firma | Alto (banco de inyección EM) | Baja (equipo y calibración) | Recuperación de clave con pocos fallos |
| Calle Viera et al. [7] | Referencia en C; validación algorítmica en Python | Salto, inversión de test, aleatorización, puesta a cero | Verificación: *c*·*t*₁·2ᵈ | Bajo | Media (nivel algorítmico, no binario) | Falsificación sin clave y contramedidas |
| Garipay [2] | STM32F417 / Cortex-M físico | Voltaje | Verificación: *c*·*t*₁·2ᵈ (Dilithium), *checksum* de WOTS+ | Medio-alto | Baja (no determinista) | Firmas falsificadas aceptadas en hardware real |
| ARCHIE [14] | QEMU, multiarquitectura | Simulado | Genérico | Nulo | Alta | Marco de simulación de fallos |
| **Este trabajo** | QEMU `mps2-an386` (Cortex-M4), `pqm4` `m4f` | Simulado vía GDB: salto de instrucción, corrupción de registro, inversión de salto | Verificación de ML-DSA-44: decisión final y barrido completo de la función | Nulo | Alta (determinista, dos compiladores, dos equipos) | Firma alterada aceptada; contramedidas evaluadas sobre el binario |

---

## 3. Metodología

### 3.1 Visión general

El trabajo sigue un enfoque de auditoría técnica por fases, cada una con su propio criterio de éxito (tabla 3). Las carpetas del repositorio usan los nombres de los bloques del plan final (`faseB`, `faseC`), que equivalen a las fases 1–2 y 3 de la propuesta.

*Tabla 3. Fases de la investigación.*

| Fase | Fechas | Qué se hace | Criterio de éxito |
|---|---|---|---|
| Fase 0 | 7–9 nov. | *Harness* de inyección sobre un objetivo de control trivial | El fallo invierte el veredicto de forma reproducible |
| Fase B (fases 1–2 de la propuesta) | 6–7 dic. | Despliegue de ML-DSA-44 de `pqm4` en QEMU; técnicas dirigidas y barrido de la verificación | Mapa de instrucciones explotables sobre el binario real |
| Fase C (fase 3 de la propuesta) | 10–11 dic. | Contramedidas, nueva campaña sobre el código endurecido y medida del coste | Reducción de los puntos explotables, con su coste medido |
| Fase física (opcional) | — | Validación por voltaje sobre STM32F407 | No realizada (trabajo futuro) |

### 3.2 Entorno experimental

Todo el trabajo se ejecuta en software, con el emulador QEMU [15] y sin hardware de terceros. Se usaron dos entornos independientes para comprobar que los resultados no dependen del compilador ni de la máquina (tabla 4).

*Tabla 4. Entornos de ejecución.*

| Elemento | Entorno A (nube) | Entorno B (equipo del autor) |
|---|---|---|
| Sistema operativo | Ubuntu 24.04.5 LTS | Arch Linux |
| Compilador | `arm-none-eabi-gcc` 13.2.1 | `arm-none-eabi-gcc` 16.2 |
| Emulador | QEMU 8.2.2 | QEMU 11.1.3 |
| Depurador | `gdb-multiarch` 15.1 | GDB 18.1 |
| Python | 3.13 | 3.14 |
| Librería | `pqm4` commit `0dd10ee` (submódulos `mupq` `0a7c576` y `pqclean` `2cc6471`) | Igual |
| Máquina emulada | `mps2-an386` (Cortex-M4 con FPU) | Igual |
| Opciones de compilación | `-O3 -mcpu=cortex-m4 -mthumb -mfloat-abi=hard -mfpu=fpv4-sp-d16` | Igual |

### 3.3 Objetivo del ataque

**El algoritmo.** ML-DSA-44 es el conjunto de parámetros de menor tamaño de FIPS 204 (equivalente a Dilithium2), con matrices de 4 × 4 polinomios, claves públicas de 1312 bytes y firmas de 2420 bytes. Una firma tiene tres partes, σ = (c̃, **z**, **h**): el desafío c̃ (32 bytes), el vector **z** y una pista **h**. Para verificarla, el verificador desempaqueta la firma, comprueba que la norma de **z** es pequeña, reconstruye a partir de la clave pública los bits altos **w**′₁ = UseHint(**h**, **Az** − *c*·**t**₁·2ᵈ), recalcula el desafío c̃′ = H(μ ‖ **w**′₁) y acepta solo si c̃′ = c̃ [1].

**La implementación.** En `pqm4`, `crypto_sign_verify` es una macro de `crypto_sign_verify_ctx` (`sign.c`, líneas 274–372), que devuelve 0 si la firma es válida y −1 si no lo es. La decisión final es un bucle que compara byte a byte los 32 bytes de c̃ y c̃′ (`c` y `c2` en el código) y devuelve −1 en cuanto encuentra una diferencia (líneas 366–368).

**El firmware objetivo** (`fi_target.c`). El firmware genera un par de claves y firma un mensaje en el propio dispositivo emulado. En la plataforma `mps2-an386`, `pqm4` usa una fuente de aleatoriedad fija, por lo que las claves son iguales en cada ejecución. Después ejecuta dos casos:

- **Caso 1:** verifica la firma válida (resultado esperado: 0, ACEPTADA).
- **Caso 2:** invierte el bit menos significativo del primer byte de la firma, que pertenece a c̃, y la verifica de nuevo (resultado esperado: −1, RECHAZADA).

Se altera c̃ y no otra parte de la firma para que la firma alterada supere el desempaquetado y la comprobación de norma y el rechazo ocurra precisamente en la comparación final, que es el punto que se quiere atacar. El veredicto de cada caso se pasa a la función `report(caso, r)`, y el *harness* lo lee del registro `r1` al entrar en ella. Así no depende de la salida de texto del emulador (problema P3).

### 3.4 Modelo de fallo y técnicas

Se adopta un **modelo de un único fallo transitorio**: en cada ejecución se inyecta exactamente un fallo, en la verificación de la firma alterada y en la primera vez que se ejecuta la instrucción elegida. Un ataque tiene éxito si esa firma pasa a ser ACEPTADA. La tabla 5 resume las técnicas.

*Tabla 5. Técnicas de inyección.*

| Técnica | Qué hace | Cómo se emula en GDB | Qué efecto físico modela |
|---|---|---|---|
| **T1** · salto dirigido | Salta cada instrucción que carga el valor de rechazo (−1) | Al llegar a la instrucción, se mueve el contador de programa a la siguiente | Salto de instrucción, un efecto habitual de los *glitches* de voltaje o reloj y de los pulsos EM y láser [3], [4] |
| **T2** · corrupción del retorno | Fuerza a 0 el valor que devuelve la función | `finish` y `set $r0 = 0` | Corrupción de un registro o de un dato |
| **T3** · inversión del test del bucle | Fuerza el *flag* Z en el salto del bucle de comparación una vez | Se activa Z antes del salto condicional | Inversión de test [7] |
| **Barrido de salto** | Salta, una a una, cada instrucción de la función | Igual que T1, una ejecución por instrucción | Salto de instrucción en cualquier punto |
| **Barrido de inversión de salto** | Fuerza, uno a uno, el camino contrario en cada salto condicional | Dos ejecuciones por salto: se fuerza el destino y la instrucción siguiente | Inversión de test en cualquier decisión |

Las técnicas dirigidas atacan los puntos que un analista elegiría a mano. Los barridos no presuponen nada y recorren la función entera, de modo que pueden encontrar puntos que nadie habría buscado, como ocurrió en la Fase B.

### 3.5 El *harness* de inyección

El *harness* es un *script* de Python (`inject.py`, solo con la biblioteca estándar) que orquesta QEMU y GDB. Para cada ejecución:

1. Lanza QEMU detenido (`-S`) con su servidor GDB en un puerto libre.
2. Genera un *script* de GDB que se detiene en la *N*-ésima entrada a la función atacada (la verificación de la firma alterada), aplica el fallo y continúa hasta `report(2, r)`.
3. Lee el veredicto del registro `r1` y lo clasifica como **ACEPTADA** (0), **RECHAZADA** (distinto de 0) o **sin veredicto**. Esta última categoría, que en los CSV aparece como `CRASH` o `TIMEOUT`, agrupa las ejecuciones que no llegan a `report`: porque el fallo provoca una excepción o bloqueo, porque la instrucción elegida no llega a ejecutarse en el caso 2, o porque se supera el tiempo límite (60 s en los barridos y 120 s en las técnicas dirigidas).
4. Escribe una fila en el CSV de resultados y una línea en el *log*.

Las direcciones de los puntos dirigidos no se escriben a mano: el *harness* desensambla cada binario con `objdump` y las localiza por patrones (las cargas de −1, el retorno y el patrón `ldrb`/`ldrb`/`cmp`/salto del bucle de comparación). Por eso funciona sin cambios con cualquier compilador, aunque las direcciones cambien. El listado 1 muestra el *script* de GDB que se genera para la técnica T1 sobre la versión sin modificar compilada con gcc 13.2.

*Listado 1. Script de GDB generado para T1 (gcc 13.2.1).*

```
target remote :PUERTO
break crypto_sign_verify_ctx
continue                  # 1.ª entrada: caso 1, firma válida
continue                  # 2.ª entrada: caso 2, firma alterada
delete
break *0x4dd0             # mov.w r5, #-1  (valor de rechazo)
continue
set $pc = 0x4dd4          # el fallo: la instrucción no se ejecuta
delete
break report if caso == 2
continue
printf "VERDICT %d\n", $r1
```

En la Fase C el *harness* se amplió con cuatro opciones: `--call` (en qué llamada a la función se inyecta, necesario cuando la firma se verifica dos veces), `--branch` (barrido de inversión de salto), `--func` (qué función se ataca) y `--jobs` (ejecuciones en paralelo).

### 3.6 Contramedidas diseñadas

Se diseñaron dos contramedidas, que dan lugar a tres variantes del firmware (tabla 6). La versión endurecida de la verificación se compila desde una copia de `sign.c` (`sign_hardened.c`, con sus diferencias en `hardening.patch`), sin modificar el submódulo `pqm4`.

*Tabla 6. Variantes evaluadas.*

| Variante | Descripción |
|---|---|
| **H0** | `pqm4` sin modificar (referencia) |
| **H1** | Comparación endurecida dentro de `crypto_sign_verify_ctx` (versión final, v3) |
| **H2** | H1 más doble verificación en el llamador |
| H1v1, H1v2 | Versiones intermedias de H1, vulnerables; se conservan como evidencia del proceso (apartado 4.3.1) |

**H1: comparación endurecida.** Sustituye el bucle con salida temprana por el código del listado 2, que combina cinco mecanismos:

- **sin salida temprana:** se acumula la diferencia de los 32 bytes, de modo que no hay un único salto que decida;
- **redundancia:** una segunda pasada, en orden inverso y con otro acumulador;
- **integridad del flujo:** se comprueba que los dos bucles completan exactamente 32 vueltas, para detectar un bucle cortado por un fallo;
- **veredicto derivado de los datos y decisión duplicada:** no hay un valor de retorno por defecto guardado en memoria; el resultado se calcula a partir de las diferencias y se vuelve a calcular con los términos en otro orden;
- **higiene de memoria:** se borran c̃ y c̃′ de la pila al terminar, para que una verificación posterior no pueda leerlos.

*Listado 2. Núcleo de la comparación endurecida H1 (`sign_hardened.c`, versión final).*

```c
volatile uint32_t diff1 = 0, diff2 = 0;
volatile unsigned int n1 = 0, n2 = 0;
uint32_t acc;
int r;
for (i = 0; i < CTILDEBYTES; ++i) {          /* 1.ª pasada */
  diff1 |= (uint32_t)(c[i] ^ c2[i]);
  n1++;
}
for (i = CTILDEBYTES; i-- > 0;) {            /* 2.ª pasada, orden inverso */
  diff2 |= (uint32_t)(c2[i] ^ c[i]);
  n2++;
}
acc = diff1 | diff2 | (n1 ^ CTILDEBYTES) | (n2 ^ CTILDEBYTES);
r = -(int)(acc != 0);                        /* 0 si acepta, -1 si rechaza */
{                                            /* borrado de c~ y c~' */
  volatile uint8_t *pc = c, *pc2 = c2;
  for (i = 0; i < CTILDEBYTES; ++i) { pc[i] = 0; pc2[i] = 0; }
}
if (((n2 ^ CTILDEBYTES) | (n1 ^ CTILDEBYTES) | diff2 | diff1) != 0) {
  r = -1;                                    /* segunda decisión, otro orden */
}
return r;
```

**H2: doble verificación en el llamador.** La técnica T2 corrompe el valor de retorno después de que la función haya terminado, así que ninguna contramedida dentro de la función puede detectarla. Por eso H2 verifica la firma dos veces y solo la acepta si ambas llamadas devuelven 0 (listado 3). Con un único fallo, el atacante solo puede alterar una de las dos.

*Listado 3. Doble verificación en el llamador (`fi_target.c`, variante H2).*

```c
static int verify_policy(size_t siglen)
{
  volatile int r1 = crypto_sign_verify(sig, siglen, msg, MLEN, pk);
  volatile int r2 = crypto_sign_verify(sig, siglen, msg, MLEN, pk);
  if (r1 == 0 && r2 == 0)
    return 0;
  return -1;
}
```

### 3.7 Métricas

- **Puntos explotables:** número de instrucciones del barrido cuyo fallo hace que se acepte la firma alterada.
- **Tasa de éxito:** porcentaje de ejecuciones de una técnica que terminan en ACEPTADA.
- **Reducción tras el endurecimiento:** diferencia en puntos explotables entre H0 y cada variante endurecida.
- **Coste en tiempo:** duración de la verificación medida con el temporizador del sistema (`hal_get_time()`, basado en SysTick) con QEMU en modo `-icount shift=0`. En este modo el reloj virtual avanza con cada instrucción ejecutada, por lo que la medida es determinista y proporcional al número de instrucciones. **No son ciclos reales** de un Cortex-M4, y por eso se dan como valores relativos.
- **Coste en código:** tamaño en bytes de las funciones afectadas según la tabla de símbolos (`arm-none-eabi-nm -S`).

### 3.8 Reproducción

El repositorio contiene todo lo necesario para repetir los experimentos. Desde la raíz:

```
git clone --recurse-submodules https://github.com/miguelandin/PQC-fault-injection-investigation.git
cd PQC-fault-injection-investigation/third_party/pqm4
git submodule update --init --recursive mupq
make PLATFORM=mps2-an386 bin/crypto_sign_ml-dsa-44_m4f_test.bin   # genera la HAL y el linker script

cd ../../experiments/faseB-mldsa44
./build.sh && python3 inject.py --sweep            # Fase B (≈ 2 min)

cd ../faseC-hardening
./campana.sh results                               # Fase C completa (≈ 15 min)
./robustez.sh                                      # pruebas de robustez (≈ 20 min)
```

`campana.sh` compila todas las variantes, ejecuta las técnicas dirigidas y los dos barridos sobre cada una, mide el coste y guarda los resultados, junto con las versiones del compilador y del emulador, en la carpeta indicada. Las dependencias y los errores habituales de instalación están documentados en el `README.md` del repositorio.

---

## 4. Desarrollo y resultados

### 4.1 Fase 0: el mecanismo, validado sobre un objetivo de control

Antes de atacar ML-DSA se validó el mecanismo de inyección sobre un programa *bare-metal* mínimo para Cortex-M4 cuya función `verify()` reproduce el punto de decisión de una verificación de firma: devuelve 0 (ACEPTADA) o 1 (RECHAZADA) y se le pasa siempre una firma inválida. Se aplicaron dos técnicas sobre ese punto: saltar la instrucción que escribe el veredicto de rechazo y forzar a 0 el valor de retorno.

Las dos técnicas consiguieron que la firma inválida fuera aceptada (2 de 2), y la ejecución sin fallo dio RECHAZADA de forma estable en ejecuciones repetidas, sin falsos positivos. Las figuras 1 a 4, capturadas en el equipo del autor, recogen la ejecución de referencia, la salida del *harness*, el CSV de resultados y la traza de la campaña. Esta fase validó el mecanismo, no el ataque a Dilithium, y así se presentó en la entrega intermedia.

![Figura 1](assets/fig1-entorno-referencia.png)

*Figura 1. Fase 0: a la izquierda, QEMU con el objetivo de control y el veredicto de referencia (FIRMA RECHAZADA); a la derecha, la ejecución del harness.*

![Figura 2](assets/fig2-tabla-campana.png)

*Figura 2. Fase 0: salida del harness. Sin fallo, RECHAZADA; con cada una de las dos técnicas, ACEPTADA.*

![Figura 3](assets/fig3-results-csv.png)

*Figura 3. Fase 0: registro de resultados (`results.csv`).*

![Figura 4](assets/fig4-injection-log.png)

*Figura 4. Fase 0: traza de la campaña (`injection_log.txt`); el veredicto se lee de un registro vía GDB.*

### 4.2 Fase B: ML-DSA-44 sin modificar (H0)

#### 4.2.1 Despliegue y caso base

ML-DSA-44 de `pqm4` compila y se ejecuta en QEMU con la plataforma `mps2-an386` de la propia librería, y su prueba funcional (`crypto_sign_ml-dsa-44_m4f_test`) termina con la firma verificada. Sobre el firmware objetivo, sin inyectar fallos, el caso 1 (firma válida) da ACEPTADA y el caso 2 (firma alterada) da RECHAZADA en todas las ejecuciones, con los dos compiladores. Ese es el punto de partida: cualquier ACEPTADA en el caso 2 se debe al fallo inyectado.

#### 4.2.2 Técnicas dirigidas

*Tabla 7. Técnicas dirigidas sobre H0 (firma alterada, un fallo).*

| Técnica | gcc 13.2.1 | gcc 16.2 |
|---|---|---|
| Sin fallo (base) | RECHAZADA | RECHAZADA |
| T1 · saltar `mov.w r5, #-1` | **ACEPTADA** (0x4dd0) | **ACEPTADA** (0x4d6c) |
| T2 · forzar `r0 = 0` al retornar | **ACEPTADA** | **ACEPTADA** |
| T3 · forzar Z en el bucle `c == c2` | RECHAZADA (0x4dce) | RECHAZADA (0x4d6a) |

El listado 4 muestra el punto de decisión en el binario compilado con gcc 13.2.1, con la línea de `sign.c` de la que procede cada instrucción.

*Listado 4. Punto de decisión de `crypto_sign_verify_ctx` en H0 (gcc 13.2.1).*

```
sign.c:353   4d70  bl     unpack_sig_h          ; desempaqueta la pista h
             4d74  mov    r5, r0                ; r5 = 0 si h es válida
             4d76  cbnz   r0, 4dd0              ; h inválida: rechazo
             ...
sign.c:366   4dc0  cmp    r3, r4                ; ¿quedan bytes por comparar?
             4dc2  beq.n  4dd4                  ; no: firma válida
sign.c:367   4dc4  ldrb.w r0, [r3], #1          ; c[i]  (c~ de la firma)
             4dc8  ldrb.w r1, [r2], #1          ; c2[i] (c~' recalculado)
             4dcc  cmp    r0, r1
             4dce  beq.n  4dc0                  ; iguales: siguiente byte
             4dd0  mov.w  r5, #-1               ; distintos: valor de rechazo
sign.c:372   4dd4  mov    r0, r5                ; valor de retorno
```

Los resultados se explican por cómo compila gcc esta función:

- **T1 funciona** porque el compilador unifica todos los caminos de salida en el registro `r5`, y `r5` ya vale 0 desde que `unpack_sig_h` validó la pista (0x4d74). Si se salta `mov.w r5, #-1`, la función devuelve ese 0: toda la decisión depende de una sola instrucción.
- **T2 funciona** por definición: el llamador recibe 0 sea cual sea el resultado de la comprobación.
- **T3 no funciona** con un solo fallo. Al alterar c̃, el desafío recalculado c̃′ es, a efectos prácticos, una salida de *hash* independiente, y difiere de c̃ en los 32 bytes (ninguno coincide en la ejecución medida con GDB). Forzar una iteración del bucle solo desplaza la discrepancia al byte siguiente. El bucle byte a byte resiste por sí solo la inversión de su test, pero no el salto de la asignación del resultado (T1).

#### 4.2.3 Barrido completo de la función

*Tabla 8. Barridos sobre H0 (firma alterada, un fallo por ejecución).*

| | gcc 13.2.1 | gcc 16.2 |
|---|---|---|
| Barrido de salto: instrucciones | 173 | 174 |
| ACEPTADA | **2** (0x4c9e, 0x4dd0) | **2** (0x4c36, 0x4d6c) |
| RECHAZADA | 145 | 146 |
| Sin veredicto | 26 | 26 |
| Inversión de salto: ejecuciones (saltos condicionales) | 20 (10) | 20 (10) |
| ACEPTADA | 0 | 0 |

Los dos puntos explotables son las mismas instrucciones con los dos compiladores, aunque cambien sus direcciones. El primero es el `mov.w r5, #-1` de T1. El segundo, a 0xbe bytes del comienzo de la función en ambos binarios, es una instrucción `mov r1, r8` que nadie habría elegido a mano y que solo encontró el barrido.

Esa instrucción prepara el segundo argumento de `unpack_sig_c`, la función que copia c̃ desde la firma a un búfer local: `r8` apunta a la firma. Si se salta, `r1` conserva el valor que dejó la llamada anterior, que resulta ser la dirección del búfer de la pila donde la función calcula c̃′ (`c2`). El listado 5, obtenido con GDB en el momento del fallo, muestra qué contiene.

*Listado 5. Contenido de memoria en el punto 0x4c9e (gcc 13.2.1, caso 2).*

```
CASO2 en 0x4c9e: r1=0x203fe210  r8=0x0000a1e4 (firma)
firma alterada  c~[0..7]:  0xff 0x4e 0x98 0xec 0x45 0x8d 0xd9 0xcc
memoria en r1   [0..7]:    0xfe 0x4e 0x98 0xec 0x45 0x8d 0xd9 0xcc
```

Ese búfer conserva todavía el c̃′ que calculó la verificación del caso 1, que al ser válida coincide con el c̃ **válido** (0xfe…), mientras que la firma contiene el alterado (0xff…). Con el fallo, la función toma como desafío el valor válido; como el resto de la firma (**z** y **h**) no se ha tocado, el c̃′ recalculado coincide con él y la firma alterada se acepta. El punto depende del escenario: exige que en esa posición de la pila quede un c̃ válido para la misma clave y el mismo mensaje. En un cargador de arranque que verifica varias imágenes seguidas, o que reintenta una verificación, esa condición no es descabellada (apartado 6.2).

En conjunto, la tasa de éxito del barrido de salto sobre H0 es de 2 de 173 instrucciones (1,2 %), y la de las técnicas dirigidas, de 2 de 3. Ningún salto condicional invertido produjo una aceptación.

### 4.3 Fase C: contramedidas

#### 4.3.1 Tres versiones hasta una comparación sin puntos explotables

La comparación endurecida necesitó tres versiones. Las dos primeras eran correctas en el código fuente, pero el barrido encontró en el binario puntos explotables que no existían en H0 (tabla 9).

*Tabla 9. Iteraciones de la contramedida H1 (gcc 13.2.1).*

| Versión | Cambio respecto a la anterior | Puntos explotables en el barrido | Causa |
|---|---|---|---|
| v1 | Comparación sin salida temprana, doble pasada, control del número de vueltas, borrado de c̃ y c̃′; resultado inicializado a −1 (`ret = -1`) | **3** (0x4dda, 0x4ddc, 0x4de2), además de T1 y T2 | Un 0 residual de la verificación anterior en la posición de `ret` (dos puntos) y un registro que ya vale 0 (uno) |
| v2 | Sin valor por defecto: el veredicto se deriva de los datos con una única decisión | **1** (0x4e48), además de T2 | El compilador reutiliza un registro que ya contiene un resultado parcial nulo |
| v3 (H1) | Decisión duplicada, recalculada con los términos en otro orden | **0**; solo T2 sigue aceptando | — |

En la **v1** (listado 6), el valor de rechazo se escribe en la pila con tres instrucciones, y saltar cualquiera de ellas acepta la firma. Si se salta la escritura (0x4de2) o el cálculo de su dirección (0x4dda), `ret` conserva el 0 que dejó en esa misma posición la verificación válida del caso 1: el mismo fenómeno de memoria residual que el punto 0x4c9e de H0, introducido esta vez por la propia contramedida. Si se salta la carga de −1 (0x4ddc), se guarda el contenido previo de `r2`, que ya vale 0.

*Listado 6. Inicialización de `ret` en H1v1 (gcc 13.2.1).*

```
sign_hardened_v1.c:374   4dda  add    r3, sp, #20      ; r3 = &ret
                         4ddc  mov.w  r2, #-1          ; ret = -1 ...
                         4de2  str    r2, [r3, #0]     ; ... se guarda en la pila
```

En la **v2** (listado 7) se eliminó el valor por defecto y el veredicto pasó a calcularse a partir de las diferencias. Pero el compilador calcula ese valor en registros y reutiliza `r4`: si se salta la última `orr`, `r4` se queda con un resultado parcial (*n*₁ XOR 32) que vale 0 porque el primer bucle dio sus 32 vueltas, y la firma se acepta.

*Listado 7. Cálculo del veredicto en H1v2 (gcc 13.2.1).*

```
sign_hardened_v2.c:386   4e3a  ldr    r4, [r3, #0]     ; r4 = n1
                         4e3e  eor.w  r4, r4, #32      ; r4 = n1 ^ 32 = 0
                         4e42  orrs   r0, r4           ; r0 = diff1 | diff2 | ...
                         4e44  eor.w  r3, r3, #32      ; r3 = n2 ^ 32
                         4e48  orr.w  r4, r0, r3       ; si se salta, r4 sigue a 0
```

La **v3** recalcula la decisión con los términos en otro orden y en otra expresión (listado 2), de forma que un único fallo en el primer cálculo ya no basta. Es la versión que se evalúa como H1 en el resto del documento.

#### 4.3.2 Resultados de las variantes finales

*Tabla 10. Resultados por variante con gcc 13.2.1 (firma alterada, un fallo).*

| Variante | T1 | T2 | Barrido de salto (ACEPTADA / instrucciones) | Inversión de salto (ACEPTADA / ejecuciones) |
|---|---|---|---|---|
| H0 | **ACEPTADA** (0x4dd0) | **ACEPTADA** | **2** / 173 | 0 / 20 |
| H1v1 | **ACEPTADA** (0x4ddc); sin veredicto (0x4e70) | **ACEPTADA** | **3** / 232 | 0 / 30 |
| H1v2 | sin veredicto (0x4e6c) | **ACEPTADA** | **1** / 221 | 0 / 22 |
| H1 | RECHAZADA (0x4e50); RECHAZADA (0x4e92) | **ACEPTADA** | **0** / 235 | 0 / 24 |
| H2 (fallo en la 1.ª verificación) | RECHAZADA (0x4f50); RECHAZADA (0x4f92) | RECHAZADA | **0** / 235 | 0 / 24 |
| H2 (fallo en la 2.ª verificación) | RECHAZADA (0x4f50); RECHAZADA (0x4f92) | RECHAZADA | **0** / 235 | 0 / 24 |

*Tabla 11. Reproducción con gcc 16.2 en el equipo del autor.*

| Variante | T1 | T2 | Barrido de salto (ACEPTADA / instrucciones) | Inversión de salto (ACEPTADA / ejecuciones) |
|---|---|---|---|---|
| H0 | ACEPTADA (0x4d6c) | ACEPTADA | **2** / 173 (0x4c36, 0x4d6c) | 0 / 20 |
| H1 | RECHAZADA o sin veredicto | ACEPTADA | **0** / 221 | 0 / 24 |
| H2 (fallo en la 1.ª verificación) | RECHAZADA o sin veredicto | RECHAZADA | **0** / 221 | 0 / 24 |
| H2 (fallo en la 2.ª verificación) | RECHAZADA o sin veredicto | RECHAZADA | **0** / 221 | 0 / 24 |

Las ejecuciones con gcc 16.2 se hicieron el 10 de diciembre, antes de corregir el barrido (problema P9), por lo que cada barrido de esa tabla excluye la última instrucción de la función, el retorno.

Los resultados son los mismos con los dos compiladores:

- **H1** elimina todos los puntos explotables del barrido dentro de la función y resiste T1, pero no puede proteger T2, porque ese fallo ocurre después del `return`, en el valor que recibe el llamador.
- **H2** cierra también T2: ninguna técnica acepta la firma alterada, se inyecte el fallo en la primera verificación o en la segunda.

La figura 5 compara los barridos de H0, de las tres versiones de H1 y de H2.

![Figura 5. Mapa del barrido de salto de instrucción](assets/fig5-mapa-barrido.png)

*Figura 5. Mapa del barrido de salto de instrucción sobre `crypto_sign_verify_ctx` (gcc 13.2.1): una celda por instrucción, coloreada según el veredicto, y a la derecha el número de puntos explotables de cada variante.*

#### 4.3.3 La decisión del llamador

H2 traslada la decisión final de `crypto_sign_verify_ctx` a la función del llamador, `verify_policy`. Para comprobar si esa nueva decisión es a su vez un punto único, se atacó también `verify_policy` en la verificación de la firma alterada (tabla 12).

*Tabla 12. Ataque a la decisión del llamador en H2 (gcc 13.2.1).*

| Técnica | Resultado |
|---|---|
| T1 · saltar la carga de −1 | RECHAZADA (0x242) |
| T2 · forzar `r0 = 0` al retornar de `verify_policy` | **ACEPTADA** |
| Barrido de salto | **0** / 33 instrucciones |
| Inversión de salto | 0 / 2 ejecuciones |

Ningún salto de instrucción ni ninguna inversión de salto en `verify_policy` acepta la firma alterada, porque las dos verificaciones devuelven −1 y la función necesita ver dos ceros. Pero forzar a 0 su propio valor de retorno (T2 aplicado al llamador) sí la acepta: la doble verificación no elimina el punto único, lo traslada un nivel más arriba.

#### 4.3.4 Coste

*Tabla 13. Coste de las contramedidas (gcc 13.2.1).*

| Variante | Tiempo de verificación (unidades de SysTick con `-icount shift=0`) | Tamaño de `crypto_sign_verify_ctx` | Tamaño de la función del llamador |
|---|---|---|---|
| H0 | 31 538 (referencia) | 516 B | 44 B |
| H1 | 31 555 (**+0,05 %**) | 708 B (**+192 B**, +37 %) | 44 B |
| H2 | 63 110 (**×2,00**) | 708 B | 88 B |

La comparación endurecida apenas cuesta: su trabajo adicional (dos bucles de 32 iteraciones y un borrado de 64 bytes) es despreciable frente al resto de la verificación, dominado por la expansión de la matriz, las NTT y Keccak. La doble verificación duplica el tiempo, como era de esperar. Estas medidas son deterministas, pero proporcionales a instrucciones y no a ciclos reales: cabe esperar que en un Cortex-M4 físico el coste relativo de H1 siga siendo despreciable y el de H2 cercano al doble, pero las cifras absolutas no son trasladables.

### 4.4 Reproducibilidad y robustez

**Determinismo.** El barrido de H0 con gcc 13.2.1 se ha ejecutado tres veces en días distintos (7, 10 y 11 de diciembre), con dos versiones del *harness*. La ejecución del 11 de diciembre, con el *harness* corregido, coincide instrucción a instrucción con la de la Fase B (173 de 173 clasificaciones idénticas), y la del 10 de diciembre coincide con ambas en las 172 instrucciones que barría (problema P9). Las mismas instrucciones dan ACEPTADA en las tres. Además, al repetir el 11 de diciembre la campaña completa de gcc 13.2.1, las 1 492 ejecuciones de las seis variantes que ya existían dieron exactamente el mismo resultado; la repetición solo añadió una fila por variante, la de la última instrucción de la función, que queda sin veredicto en todas.

**Dos equipos y dos compiladores.** Con gcc 16.2, en el equipo del autor, cambian las direcciones pero no las instrucciones explotables ni ninguna conclusión (tablas 7, 8 y 11). Entre dos ejecuciones en ese equipo, la clasificación de 2 de las 173 instrucciones de H0 cambió entre RECHAZADA, CRASH y TIMEOUT, nunca hacia ni desde ACEPTADA. La causa es el propio *harness*, que espera un tiempo fijo a que QEMU arranque y aplica un límite de tiempo de reloj; en un equipo con carga, alguna ejecución puede quedarse sin veredicto por motivos ajenos al fallo (problema P8).

**Otras firmas.** Para descartar que los resultados dependan de una firma concreta, se repitió la campaña completa de H0, H1 y H2 con cuatro combinaciones de mensaje firmado y byte alterado de c̃ (tabla 14).

*Tabla 14. Pruebas de robustez (gcc 13.2.1): puntos explotables en el barrido de salto y resultado de T1 y T2.*

| Mensaje firmado | Byte de c̃ alterado | H0 | H1 | H2 |
|---|---|---|---|---|
| `Firmware-v1.0-actualizacion-OTA` | 17 | 2 / 173 · T1 A · T2 A | 0 / 235 · T1 R · T2 A | 0 / 235 · T1 R · T2 R |
| `Firmware-v1.0-actualizacion-OTA` | 31 | 2 / 173 · T1 A · T2 A | 0 / 235 · T1 R · T2 A | 0 / 235 · T1 R · T2 R |
| `Bootloader-stage2-build-20261211` | 0 | 2 / 173 · T1 A · T2 A | 0 / 235 · T1 R · T2 A | 0 / 235 · T1 R · T2 R |
| `x` | 0 | 2 / 173 · T1 A · T2 A | 0 / 235 · T1 R · T2 A | 0 / 235 · T1 R · T2 R |

*Cada celda: puntos explotables en el barrido de salto / instrucciones barridas · resultado de T1 · resultado de T2 (A = ACEPTADA, R = RECHAZADA o sin veredicto).*

En las cuatro combinaciones el patrón es el mismo que con la firma original: H0 tiene dos puntos explotables y acepta con T1 y T2; H1 no tiene ninguno y solo acepta con T2; H2 no acepta con ninguna técnica. Ninguna inversión de salto acepta la firma en ninguna variante. En las combinaciones probadas, los resultados no dependen del mensaje firmado ni del byte de c̃ que se altere.

### 4.5 Resumen de evidencias

*Tabla 15. Evidencias y su ubicación en el repositorio.*

| Evidencia | Ubicación |
|---|---|
| Capturas de la Fase 0 (figuras 1–4) | `docs/assets/fig1-entorno-referencia.png` … `fig4-injection-log.png` |
| Código de la Fase 0 | `experiments/fase0-control/` |
| Firmware, compilación y *harness* de la Fase B | `experiments/faseB-mldsa44/` (`fi_target.c`, `build.sh`, `inject.py`) |
| Resultados de la Fase B | `experiments/faseB-mldsa44/results/` (gcc 13.2.1) y `results/gcc16/` (`results.csv`, `injection_log.txt`) |
| Contramedidas | `experiments/faseC-hardening/` (`sign_hardened.c`, `sign_hardened_v1.c`, `sign_hardened_v2.c`, `hardening.patch`, `fi_target.c`) |
| *Scripts* de la Fase C | `build.sh`, `inject.py`, `campana.sh`, `robustez.sh` |
| Resultados de la Fase C | `experiments/faseC-hardening/results/` (gcc 13.2.1, con `toolchain.txt` y `bench.txt`) y `results/gcc16/` |
| Pruebas de robustez | `experiments/faseC-hardening/results/robustez/` |
| Mapa del barrido (figura 5) | `docs/assets/fig5-mapa-barrido.png` |
| Historial de cambios | `docs/CHANGELOG.md` y el historial de *commits* |
| Registro de uso de IA | `docs/assets/prompts.md` y `docs/assets/registro-ia-diciembre.md` (anexo C) |

---

## 5. Problemas encontrados y soluciones

*Tabla 16. Problemas y cómo se resolvieron.*

| N.º | Fase | Problema | Solución |
|---|---|---|---|
| P1 | Propuesta | El ataque físico con un montaje casero tenía un *jitter* alto frente a una ventana de nanosegundos: muchos reinicios y pocos fallos útiles. | Paso a la emulación determinista con QEMU + GDB; la validación física queda como objetivo opcional. |
| P2 | Propuesta | Atacar Dilithium, SPHINCS+ y XMSS no cabía en el plazo. | Alcance reducido a ML-DSA. |
| P3 | Fase 0 | El *harness* leía el veredicto de la salida de texto de QEMU, que daba lecturas erróneas (`??`) con el depurador conectado en la máquina del autor. | El veredicto se lee de un registro vía GDB, de forma determinista e independiente de la versión de QEMU. |
| P4 | Fase 0 | En el modo manual de demostración, dos sesiones intentaban usar el mismo puerto de GDB. | Objetivo `make` separado que se conecta a un servidor GDB ya lanzado. |
| P5 | Fase B | Integrar `pqm4` en *bare-metal* parecía exigir portar el arranque, el *linker script* y la capa de hardware de la Fase 0. Faltaban además submódulos (`mupq`, `pqclean`) y, en Arch Linux, la librería `newlib` (`nosys.specs`). | Uso de la plataforma `mps2-an386` que ya trae `pqm4`; inicialización recursiva de submódulos; paquete `arm-none-eabi-newlib`. Todo documentado en el `README.md`. |
| P6 | Fase B | Si la firma alterada fallaba una comprobación anterior (formato o norma), el rechazo no ocurría en la comparación que se quería atacar. | Alterar un byte de c̃, que supera esas comprobaciones y solo se detecta en la comparación final. |
| P7 | Fase B | Las direcciones de las instrucciones cambian con el compilador. | El *harness* localiza los puntos dirigidos en el desensamblado de cada binario. |
| P8 | Fases B y C | La categoría sin veredicto mezcla excepciones, instrucciones no alcanzadas y límites de tiempo, y en el equipo del autor dos clasificaciones cambiaron entre ejecuciones. | Se documenta como limitación del *harness*; no afecta a ningún resultado ACEPTADA. Mejora pendiente: esperar a que el puerto de GDB esté disponible en lugar de un tiempo fijo. |
| P9 | Fase C | Al filtrar las constantes `.word` del desensamblado, el barrido dejó de incluir la última instrucción de cada función (el retorno), de modo que contaba una instrucción menos que en la Fase B. | Se corrigió el cálculo de la instrucción siguiente y se repitió la campaña completa con gcc 13.2.1 el 11 de diciembre. |
| P10 | Fase C | La primera versión de la contramedida introdujo tres puntos explotables por un valor residual en la pila. | Veredicto derivado de los datos, sin valor por defecto (v2). |
| P11 | Fase C | La segunda versión introdujo un punto por la reutilización de un registro. | Decisión duplicada con otro orden de términos (v3). |
| P12 | Fase C | La corrupción del valor de retorno (T2) no se puede detectar desde dentro de la función, y el *harness* solo sabía inyectar en la segunda llamada. | Doble verificación en el llamador (H2) y opciones `--call` y `--func` en el *harness*. |
| P13 | Fase C | QEMU no simula ciclos reales, y la primera medida del coste con el temporizador variaba de una ejecución a otra porque seguía el reloj del equipo. | Medida con `-icount shift=0`, determinista y proporcional a las instrucciones ejecutadas, presentada como coste relativo. |
| P14 | Fase C | Al reproducir la campaña con gcc 16.2, los resultados nuevos sobrescribieron en el equipo del autor los de gcc 13.2.1. | Carpeta de resultados separada por compilador (`results/gcc16/`) y recuperación de los originales desde la copia versionada. |
| P15 | Planificación | El trabajo técnico estuvo parado entre el 9 de noviembre y el 5 de diciembre. | Replanificación con bloques acotados en el tiempo y horas de corte, y priorización de lo que hacía defendible la memoria. |

---

## 6. Discusión de los resultados

### 6.1 Respuesta a la pregunta de investigación

**Sí, la verificación es vulnerable.** En la implementación de referencia de ML-DSA-44 para Cortex-M4, un único fallo basta para que se acepte una firma alterada, y hay tres formas de conseguirlo: saltar la instrucción que fija el rechazo, corromper el valor de retorno o desviar un puntero hacia un desafío válido residual. La hipótesis de partida se confirma: la fortaleza matemática de ML-DSA no interviene en ninguno de estos ataques.

**Sí, hay contramedidas de software con un coste asumible.** La comparación endurecida elimina todos los puntos explotables dentro de la función por un coste despreciable (+0,05 % de tiempo y 192 bytes). La corrupción del valor de retorno exige, además, actuar en el llamador; la doble verificación lo consigue a cambio de duplicar el tiempo de verificación. Si ese coste es asumible depende de dónde se verifique: en un arranque, que verifica una vez por encendido, lo es; en una verificación muy frecuente habría que valorarlo.

### 6.2 Qué significan los resultados

**La decisión era una sola instrucción.** El código fuente de `pqm4` tiene varios `return -1` y un `return 0`, pero el compilador los reúne en un único registro de salida. La decisión de aceptar o rechazar la firma, en el binario, depende de la instrucción `mov.w r5, #-1`. Esto no es un error de `pqm4`, que no pretende resistir fallos, sino una consecuencia normal de la optimización: un código que no se ha escrito pensando en fallos tiende a concentrar sus decisiones.

**Un bucle largo resiste por sí solo la inversión de su test.** T3 y el barrido de inversión de salto no encontraron ningún punto explotable en H0: como c̃′ difiere de c̃ en sus 32 bytes, haría falta un fallo por cada byte. Esto concuerda con la observación de Calle Viera et al. de que atacar la comprobación final puede requerir más fallos que atacar la parte algebraica [7]. Pero la protección es solo frente a ese modelo: saltar la asignación del resultado (T1) basta.

**Todos los puntos explotables tienen solo dos causas.** Los seis puntos encontrados en el código sin endurecer y en las versiones intermedias se explican por un registro que ya vale 0 (0x4dd0 en H0, 0x4ddc en v1 y 0x4e48 en v2) o por un 0 residual en la pila (0x4c9e en H0, y 0x4dda y 0x4de2 en v1). El 0 es a la vez el valor que significa aceptar y el valor más habitual en registros y memoria recién usados, de modo que un fallo que impide escribir o calcular algo tiende a dejar justamente un 0. De ahí una lección de diseño que ya apuntaba la propuesta: el valor de éxito interno no debería ser fácil de obtener por accidente.

**La memoria compartida entre verificaciones es una superficie de ataque.** En teoría, cada verificación es independiente. En la práctica, todas usan la misma pila, y una verificación válida deja allí datos que un fallo puede hacer leer a la siguiente. Este efecto apareció dos veces: en `pqm4` sin modificar (0x4c9e) y en la primera versión de la contramedida. Un cargador de arranque que verifica varias etapas, o que reintenta una verificación, crea exactamente esa situación. El punto 0x4c9e es, además, un fallo sobre un puntero, el mismo tipo de punto único que Kelassery Valsaraj y Ravi han señalado en el muestreo de ML-KEM y ML-DSA [10]: en ambos casos, desviar una sola dirección basta para anular la seguridad de la operación.

**El endurecimiento hay que validarlo sobre el binario.** Las versiones v1 y v2 de la contramedida eran correctas en C y habrían superado una revisión del código fuente. Fallaron por decisiones del compilador (dónde guardar una variable y qué registro reutilizar) que no son visibles en el fuente. Una contramedida solo es tan buena como el binario que genera, y ese binario cambia con cada versión del compilador o cada opción de optimización. Un entorno como el de este trabajo hace barato comprobarlo en cada cambio.

**No existe un último punto inmune.** La doble verificación cierra el fallo sobre el valor de retorno de la verificación, pero el barrido de `verify_policy` muestra que el mismo fallo, aplicado al valor que devuelve el llamador, vuelve a aceptar la firma (tabla 12). Siempre hay una última decisión, la que ejecuta o no el firmware, y ninguna redundancia de software la elimina por completo: solo la traslada. En un dispositivo real, esa última decisión debe endurecerse con el mismo cuidado (comprobaciones repetidas antes de saltar al firmware, valores de éxito difíciles de falsificar) y complementarse con defensas de hardware, como los detectores de *glitches*.

**La doble verificación protege más de lo que se ha medido.** Bajo el modelo de un solo fallo, H2 también debería resistir los ataques algebraicos de [7] y [2]: la firma falsificada solo es válida con el fallo, y la segunda verificación se ejecuta sin él. Es un razonamiento, no un resultado, porque este trabajo no ha reproducido esos ataques.

### 6.3 Comparación con los trabajos previos

Los resultados concuerdan con la literatura: la comprobación final de la verificación es un punto único de fallo [6], [7], y `pqm4` es vulnerable a fallos en la verificación, como Garipay demostró sobre hardware [2]. La aportación de este trabajo es complementaria. Frente al trabajo físico, localiza las instrucciones exactas, de forma exhaustiva y reproducible. Frente al trabajo analítico, trabaja sobre el binario real, que es donde se ha visto que se deciden las cosas. Las contramedidas de [7] protegen la parte algebraica; las de este trabajo protegen la decisión. Una implementación robusta necesitaría las dos.

### 6.4 Validez

**Validez interna.** Los resultados son deterministas: tres ejecuciones del barrido de H0 en días distintos coinciden, la repetición de la campaña completa reprodujo exactamente sus 1 492 ejecuciones anteriores, y los puntos explotables son los mismos con dos compiladores, dos versiones de QEMU y dos equipos. El caso base no produce falsos positivos. Los cambios de clasificación observados afectan solo a instrucciones no explotables (problema P8).

**Validez de constructo.** El salto de instrucción, la corrupción de un registro y la inversión de un test son modelos de fallo establecidos en la literatura, que los ataques físicos producen en la práctica [3], [4], [5]. Pero son abstracciones: un *glitch* real puede saltar varias instrucciones a la vez, corromper el código de operación leído de la flash o afectar a datos en memoria, y su efecto exacto depende del chip.

**Validez externa.** QEMU no modela el *pipeline*, la precarga de instrucciones ni los tiempos de acceso a la flash de un Cortex-M4 real, y la máquina `mps2-an386` no es una placa STM32F4. Los resultados se refieren a una implementación (`m4f`), un conjunto de parámetros (ML-DSA-44) y unas opciones de compilación (`-O3`). Con otra implementación, como `mldsa-native`, habría que repetir la campaña. Por otra parte, el método sí es general: el *harness* recalcula los objetivos para cualquier binario.

### 6.5 Limitaciones

- **Modelo de un solo fallo.** Un atacante capaz de inyectar dos fallos coordinados, algo factible con plataformas de inyección múltiple de bajo coste [16], podría atacar las dos verificaciones de H2 o las dos decisiones de H1.
- **Alcance del barrido.** Se barren las instrucciones de la propia función de verificación (y del llamador en H2), no las de las funciones a las que llama (desempaquetado, NTT, Keccak). Los ataques algebraicos de [7] actúan precisamente ahí y requieren firmas construidas a propósito, que no se han generado.
- **Fallos sobre datos.** No se han modelado fallos sobre la memoria (por ejemplo, invertir bits de la clave pública o de un vector intermedio) ni sobre el código de operación.
- **Emulación.** Ningún resultado se ha validado sobre hardware físico (O6).
- **Coste.** Medido en instrucciones, no en ciclos reales, y solo con gcc 13.2.1.
- **Implementación.** Una única implementación, de una librería que ya no se mantiene [13]; los resultados no se pueden extrapolar sin más a otras.

---

## 7. Impacto organizacional

### 7.1 Dónde se juega la verificación de firma

La verificación de una firma es la decisión que separa el código legítimo del manipulado en varios puntos críticos de una organización:

- **Arranque seguro.** La raíz de confianza del chip verifica la firma del firmware antes de ejecutarlo. Proyectos como OpenTitan o Caliptra 2.0 ya incorporan firmas post-cuánticas [2].
- **Actualizaciones de firmware.** El dispositivo instala una actualización solo si su firma es válida. Es el canal por el que una flota entera recibe código nuevo.
- **Dispositivos que custodian claves.** Los módulos de seguridad hardware (HSM), las tarjetas inteligentes y los elementos seguros verifican firmas para autorizar operaciones o cargar aplicaciones.
- **Cadena de suministro.** Fabricantes, integradores y talleres de reparación manejan los dispositivos con acceso físico antes y después del despliegue.

En todos estos casos la verificación es la única barrera, y su resultado es binario.

### 7.2 Qué significa el resultado para una organización

Aceptar una firma falsa en el arranque o en una actualización equivale a **ejecutar firmware arbitrario con los privilegios más altos del dispositivo**. A partir de ahí el atacante puede persistir, extraer claves o datos, o usar el dispositivo como punto de entrada a la red. Y este trabajo muestra que, en la implementación de referencia, basta un único fallo para conseguirlo, sin la clave privada y sin romper el algoritmo.

El ataque exige acceso físico, lo que limita quién puede ejecutarlo: alguien de dentro, un actor de la cadena de suministro o quien se haga con un dispositivo desplegado en campo. Pero dos factores agravan el riesgo:

- **Las flotas ejecutan el mismo binario.** El punto explotable que se localiza en un dispositivo es el mismo en todos los de su modelo y versión de firmware.
- **Localizar el punto ya es barato.** Un entorno como el de este trabajo encuentra los puntos explotables en minutos y sin hardware. Al atacante solo le queda ajustar la temporización del fallo físico, que es lo que Garipay demostró sobre una placa real [2]. La misma herramienta que sirve para defender abarata el ataque, y eso refuerza la urgencia de endurecer.

### 7.3 Por qué la robustez matemática no basta

FIPS 204 define la seguridad de ML-DSA frente a un adversario con un ordenador cuántico, pero no dice nada de cómo se comporta una implementación concreta cuando el hardware falla [1]. `pqm4` es un marco de pruebas y *benchmarking* [12], y aun así es la base de referencia para Cortex-M4. Una organización que la integre tal cual hereda un punto de fallo único en la decisión más crítica del dispositivo.

Los resultados de la Fase C añaden un segundo aviso: **endurecer el código fuente no garantiza endurecer el binario**. Dos versiones de la contramedida que habrían superado una revisión de código fueron explotables en el binario. Una organización no puede dar por buena una implementación endurecida sin pruebas de fallos sobre el binario que va a desplegar.

### 7.4 El calendario de la migración agrava el riesgo

La firma de software y firmware es la categoría con el plazo más temprano de CNSA 2.0, la guía de la NSA para los sistemas de seguridad nacional de EE. UU.: preferir algoritmos post-cuánticos desde 2025 y usarlos en exclusiva en 2030 [17]. Para esa categoría, CNSA 2.0 recomienda los esquemas basados en *hash* LMS y XMSS; ML-DSA es su algoritmo de firma de uso general [17]. Que el algoritmo cambie no elimina el problema: Garipay mostró que XMSS y SPHINCS+ también aceptan firmas falsas con fallos de voltaje [2], de modo que la fragilidad está en la implementación y no en la familia del algoritmo.

La prisa no se debe al riesgo de *cosechar ahora y descifrar después* que describe Aumasson [11], que afecta a la confidencialidad y no a las firmas. Se debe a la **vida útil de los dispositivos**: un chip que se despliega hoy tendrá que seguir verificando firmas cuando exista un ordenador cuántico, y su raíz de confianza no se puede cambiar después. Las organizaciones van a desplegar con prisa implementaciones post-cuánticas nuevas y, con ellas, una superficie de ataque física todavía poco auditada.

### 7.5 Gobernanza: auditar implementaciones, no solo algoritmos

Aumasson propone gestionar la transición en cuatro fases continuas: observar (inventario), evaluar (triaje de riesgos), decidir y actuar [11]. Este trabajo sugiere ampliar las dos centrales:

- **Evaluar** no debería limitarse a qué algoritmo usa cada sistema. En los dispositivos con exposición física hay que preguntar también **qué implementación** usan y si se ha evaluado su resistencia a fallos.
- **Decidir** debería incluir requisitos a los proveedores: evidencias de pruebas de inyección de fallos sobre la verificación y la confirmación de que el binario entregado es el que se evaluó.

La agilidad criptográfica, la capacidad de cambiar de algoritmo sin rehacer el sistema, suele entenderse como un problema de interfaces y protocolos. Este trabajo muestra que **cada cambio de algoritmo, de librería o de compilador reabre la superficie de fallos**, y por tanto la evaluación tiene que repetirse. Una campaña de fallos en emulación, determinista y sin hardware, se puede integrar en el ciclo de desarrollo igual que las pruebas funcionales.

### 7.6 Recomendaciones

1. **Inventariar los puntos de verificación de firma con exposición física** (arranque seguro, actualizaciones, dispositivos de campo) y priorizarlos según el impacto de aceptar código falso.
2. **Exigir una comparación endurecida en la verificación.** En este trabajo cuesta un +0,05 % de tiempo y 192 bytes de código, y elimina todos los puntos explotables dentro de la función con el modelo de un solo fallo.
3. **Verificar dos veces en las decisiones críticas** y **endurecer también la decisión final de la aplicación**: la doble verificación cierra el fallo sobre el valor de retorno a cambio de duplicar el tiempo, pero la última decisión, la que ejecuta o no el firmware, debe protegerse con el mismo cuidado.
4. **Borrar de la memoria los datos de cada verificación** al terminar. En este trabajo, los restos de una verificación anterior en la pila causaron tres de los puntos explotables.
5. **Validar las contramedidas sobre el binario final** con una campaña de fallos repetida en cada cambio de compilador, opciones o librería, idealmente dentro de la integración continua.
6. **Complementar con defensas de hardware y validación física** en los dispositivos de mayor riesgo. La emulación cubre el modelo de fallo de software, pero no los efectos físicos reales ni los ataques con varios fallos coordinados.
7. **Trasladar estos requisitos a los proveedores** en los pliegos y contratos de compra de dispositivos y componentes.

---

## 8. Consideraciones éticas y divulgación

**Entorno.** Todos los experimentos se ejecutaron en emulación, sobre código abierto y en equipos propios. No se ha atacado ningún sistema ni dispositivo de terceros.

**Doble uso.** El entorno y los resultados sirven tanto para defender como para atacar: indican qué instrucción hay que perturbar. Se publican porque su valor defensivo (evaluar contramedidas sobre el binario de forma barata y reproducible) es mayor que la ventaja que dan a un atacante, que sigue necesitando acceso físico y la capacidad de inyectar fallos con precisión, y porque la clase de ataque ya es pública.

**Divulgación coordinada.** Esta investigación no ha dado lugar a una vulnerabilidad no publicada, por cuatro motivos:

1. La clase de ataque es pública: la sensibilidad de la verificación de las firmas basadas en retículos a los fallos está documentada desde 2016 [6], se analizó para Dilithium en 2023 [7] y se demostró sobre hardware con `pqm4` en 2025 [2].
2. `pqm4` es un marco de pruebas y *benchmarking* que no afirma resistir fallos [12], y sus mantenedores han anunciado que ya no se mantiene y que se archivará a partir de enero de 2027 [13].
3. Todos los ataques requieren acceso físico y la capacidad de inyectar fallos, el modelo de amenaza conocido de esta clase.
4. El punto de memoria residual es una variante de esa misma clase que depende del escenario de prueba.

Por ello no se ha iniciado ningún proceso de divulgación ni se ha retenido información en esta memoria. Si en el trabajo futuro se encontraran los mismos puntos en una implementación mantenida, como `mldsa-native`, se comunicarían a sus mantenedores antes de publicar los detalles.

---

## 9. Conclusiones y trabajo futuro

### 9.1 Conclusiones

1. **Un solo fallo basta.** En la implementación de referencia de ML-DSA-44 para Cortex-M4, un único fallo acepta una firma alterada de tres formas: saltando la instrucción de rechazo, corrompiendo el valor de retorno o desviando la lectura del desafío hacia un valor válido residual. La hipótesis de partida queda confirmada.
2. **El punto de decisión es una sola instrucción en el binario,** aunque el código fuente tenga varios caminos de salida, porque el compilador los unifica.
3. **Una comparación endurecida elimina los puntos explotables dentro de la función** por un coste despreciable (+0,05 % de tiempo y 192 bytes), y **la doble verificación cierra el fallo sobre el valor de retorno** al doble de coste.
4. **Las contramedidas deben validarse sobre el binario.** Dos versiones correctas en C fueron explotables por decisiones del compilador que no se ven en el fuente.
5. **La memoria compartida entre verificaciones es una superficie de ataque** que apareció tanto en la implementación original como en la primera contramedida.
6. **La emulación determinista es una herramienta práctica** para esta evaluación: los puntos explotables se localizan de forma exhaustiva y reproducible, con dos compiladores y dos equipos, sin hardware.

### 9.2 Cumplimiento de los objetivos

*Tabla 17. Grado de cumplimiento de los objetivos.*

| Objetivo | Estado | Evidencia |
|---|---|---|
| O1 · ML-DSA en Cortex-M4 emulado | Cumplido | ML-DSA-44 de `pqm4` (`m4f`) en QEMU `mps2-an386`, casos válido y alterado (4.2.1) |
| O2 · *Harness* determinista | Cumplido | `inject.py`; tres ejecuciones idénticas; dos compiladores y dos equipos (4.4) |
| O3 · Caracterizar el modelo de fallo explotable | Cumplido | Barridos de salto e inversión de salto: 2 puntos explotables de 173 instrucciones, más T1 y T2 (4.2) |
| O4 · Contramedidas y su eficacia | Cumplido | H1: 0 puntos dentro de la función; H2: 0 aceptaciones con todas las técnicas (4.3) |
| O5 · Coste de las contramedidas | Cumplido parcialmente | Coste relativo en instrucciones y tamaño de código; no en ciclos reales (4.3.4) |
| O6 · Validación física (opcional) | No realizado | Trabajo futuro (9.3) |

### 9.3 Trabajo futuro

- **Validación física (O6):** reproducir T1 y el punto de memoria residual con fallos de voltaje sobre una STM32F407, y medir el coste de H1 y H2 en ciclos reales.
- **Ampliar el barrido** a las funciones llamadas por la verificación, para cubrir los escenarios algebraicos de [7] y [2], y generar firmas falsificadas que permitan comprobar si H2 los neutraliza.
- **Modelos de fallo más ricos:** varios fallos coordinados, fallos sobre datos en memoria y corrupción del código de operación, en la línea de ARCHIE [14].
- **Otras implementaciones y parámetros:** `mldsa-native`, ML-DSA-65 y ML-DSA-87, otras opciones de compilación y, por coherencia con CNSA 2.0, LMS y XMSS.
- **Integración continua:** convertir la campaña en una prueba automática que se ejecute con cada cambio de compilador o de código.
- **Mejoras del *harness*:** separar las causas de la categoría sin veredicto y sustituir la espera fija por una comprobación del puerto de GDB.

---

## 10. Uso de IA

### 10.1 Herramientas

- **Claude (Anthropic)**, en un proyecto de claude.ai con un entorno de ejecución Linux en la nube, que permitió compilar y ejecutar los experimentos con gcc 13.2.1, QEMU 8.2.2 y GDB 15.1 (entorno A de la tabla 4). Se usó entre el 7 y el 11 de noviembre y entre el 5 y el 11 de diciembre.
- **Gemini (Google)**, en la primera entrega, para redactar las fichas de las charlas analizadas.

### 10.2 Tareas realizadas con IA

*Tabla 18. Tareas realizadas con IA.*

| Fase | Tarea |
|---|---|
| 1.ª entrega | Redacción formal de las fichas y del análisis de las charlas a partir de las notas del autor (Gemini). |
| Entrega intermedia | Programa de control, arranque, *linker script* y *harness* de la Fase 0; corrección del *harness* (lectura del veredicto por registro); redacción y maquetación de la memoria intermedia y del registro de cambios. |
| Planificación | Propuesta del plan de trabajo de la entrega final, con bloques acotados en el tiempo. |
| Fase B | Localización de la función de verificación en `pqm4`; firmware objetivo, *script* de compilación y *harness*; ejecución de la campaña con gcc 13.2.1 en el entorno de la IA; análisis de los dos puntos explotables y documentación. |
| Fase C | Diseño e implementación de las contramedidas (versiones v1 a v3 y doble verificación); ampliación del *harness*; ejecución de las campañas con gcc 13.2.1, medida del coste, pruebas de robustez y corrección del barrido (P9). |
| Memoria final | Búsqueda y verificación de referencias; redacción del estado del arte, del impacto organizacional y de esta memoria; preparación de tablas y figuras a partir de los CSV. |

**El código de las fases 0, B y C lo generó la IA.** El autor lo ejecutó, reprodujo sus resultados en su equipo con otro compilador y validó las decisiones y los textos (apartado 10.3).

### 10.3 Tareas realizadas sin IA

- Elección del tema y del objetivo de la investigación.
- Búsqueda, visionado y toma de notas de las charlas; selección de las fuentes.
- Decisiones de enfoque y de alcance, como el paso a la emulación, el límite de tiempo del intento sobre ML-DSA real y la incorporación de las contramedidas, en varios casos eligiendo entre alternativas que propuso la IA.
- Ejecución de los experimentos en el equipo propio (Arch Linux, gcc 16.2): Fase 0, Fase B y Fase C.
- Capturas de pantalla de la Fase 0 (figuras 1–4).
- Comprobación de los datos de las charlas contra los vídeos originales.
- Control de versiones del repositorio y revisión y validación de los borradores.

### 10.4 Verificación aplicada

- **Reproducción independiente:** los resultados principales que la IA obtuvo con gcc 13.2.1 en su entorno (fase B y variantes H0, H1 y H2 de la fase C) se reprodujeron en el equipo del autor con gcc 16.2, con los mismos puntos explotables y las mismas conclusiones (4.4). Las versiones intermedias de la contramedida, el ataque a la decisión del llamador y las pruebas de robustez solo se han ejecutado con gcc 13.2.1.
- **Determinismo:** el barrido de referencia se repitió tres veces en días distintos, y la campaña completa dos veces, con resultados idénticos (4.4).
- **Cifras:** todas las cifras de esta memoria se recalcularon con *scripts* a partir de los CSV del repositorio.
- **Fuentes:** cada referencia se contrastó con su fuente primaria (IACR ePrint, DOI, NIST, repositorio de `pqm4`). En esa revisión se corrigió una atribución (el trabajo de Bindel et al. analiza BLISS, ring-TESLA y GLP, no Dilithium) y se descartó una referencia que no se pudo verificar.
- **Código:** cada *script* se validó por su efecto real en el emulador. Las contramedidas se validaron con el barrido completo, que es el que detectó los fallos de las versiones v1 y v2.

### 10.5 Registro de uso

El registro de uso se adjunta en el anexo C: `docs/assets/prompts.md` (hasta la entrega intermedia) y `docs/assets/registro-ia-diciembre.md` (entrega final).

---

## Referencias

[1] National Institute of Standards and Technology, "Module-Lattice-Based Digital Signature Standard", FIPS 204, ago. 2024, doi: 10.6028/NIST.FIPS.204.

[2] F. Garipay, "Bypassing PQC Signature Verification with Fault Injection", Black Hat USA, 2025. [En línea]. Disponible: https://www.youtube.com/watch?v=JS30uepSuMo

[3] P. Ravi, D. B. Roy, S. Bhasin, A. Chattopadhyay y D. Mukhopadhyay, "Number 'Not Used' Once - Practical Fault Attack on pqm4 Implementations of NIST Candidates", en *Proc. COSADE*, LNCS 11421, 2019, pp. 232–250. Cryptology ePrint Archive, 2018/211.

[4] J. Dutertre, T. Riom, O. Potin y J. Rigaud, "Experimental Analysis of the Laser-Induced Instruction Skip Fault Model", en *Proc. NordSec*, 2019.

[5] J. Breier y X. Hou, "How Practical Are Fault Injection Attacks, Really?", *IEEE Access*, vol. 10, pp. 113122–113130, 2022.

[6] N. Bindel, J. Buchmann y J. Krämer, "Lattice-Based Signature Schemes and Their Sensitivity to Fault Attacks", en *Proc. FDTC*, 2016, pp. 63–77.

[7] A. Calle Viera, A. Berzati y K. Heydemann, "Fault Attacks Sensitivity of Public Parameters in the Dilithium Verification", en *Proc. CARDIS*, 2023. Cryptology ePrint Archive, 2023/1796.

[8] L. Groot Bruinderink y P. Pessl, "Differential Fault Attacks on Deterministic Lattice Signatures", *IACR Trans. Cryptographic Hardware and Embedded Systems*, vol. 2018, n.º 3, pp. 21–43, 2018.

[9] P. Ravi, M. P. Jhanwar, J. Howe, A. Chattopadhyay y S. Bhasin, "Exploiting Determinism in Lattice-based Signatures: Practical Fault Attacks on pqm4 Implementations of NIST Candidates", en *Proc. AsiaCCS*, 2019. Cryptology ePrint Archive, 2019/769.

[10] H. Kelassery Valsaraj y P. Ravi, "When Randomness Isn't Random: Practical Fault Attack on Post-Quantum Lattice Standards", Cryptology ePrint Archive, 2025/2009, 2025 (preprint).

[11] J.-P. Aumasson, "Post-Quantum Cryptography: A Realistic Guide to Manage the Transition", Black Hat Asia, 2026. [En línea]. Disponible: https://www.youtube.com/watch?v=_M0of-6aLpk

[12] M. J. Kannwischer, J. Rijneveld, P. Schwabe y K. Stoffelen, "pqm4: Testing and Benchmarking NIST PQC on ARM Cortex-M4", Cryptology ePrint Archive, 2019/844, 2019.

[13] mupq, "pqm4: Post-quantum crypto library for the ARM Cortex-M4", repositorio de código, commit 0dd10ee, nov. 2026. [En línea]. Disponible: https://github.com/mupq/pqm4

[14] F. Hauschild, K. Garb, L. Auer, B. Selmke y J. Obermaier, "ARCHIE: A QEMU-Based Framework for Architecture-Independent Evaluation of Faults", en *Proc. FDTC*, 2021, doi: 10.1109/FDTC53659.2021.00013.

[15] F. Bellard, "QEMU, a Fast and Portable Dynamic Translator", en *Proc. USENIX Annual Technical Conference, FREENIX Track*, 2005.

[16] L. Claudepierre, P. Péneau, D. Hardy y E. Rohou, "TRAITOR: A Low-Cost Evaluation Platform for Multifault Injection", en *Proc. ASSS*, 2021.

[17] National Security Agency, "Announcing the Commercial National Security Algorithm Suite 2.0", Cybersecurity Advisory, sep. 2022.

---

## Anexos

### Anexo A. Estructura del repositorio

```
README.md                       instalación, dependencias y problemas conocidos
docs/
  memoria-entrega-intermedia.md
  memoria-final.md              este documento
  CHANGELOG.md                  historial de cambios
  plan-final.md                 plan de la entrega final
  drafts/                       borradores de secciones
  assets/                       figuras y registros de uso de IA
experiments/
  fase0-control/                Fase 0: objetivo de control y harness inicial
  faseB-mldsa44/                Fase B: firmware, compilación, harness y resultados
  faseC-hardening/              Fase C: contramedidas, campaña, robustez y resultados
third_party/pqm4/               submódulo pqm4 (commit 0dd10ee)
```

### Anexo B. Glosario

- **Bare-metal:** programa que se ejecuta directamente sobre el microcontrolador, sin sistema operativo.
- **c̃ (desafío):** primer campo de una firma ML-DSA; el verificador lo recalcula y compara con el de la firma.
- **Glitch:** perturbación breve del voltaje o del reloj que hace que la CPU ejecute mal una instrucción.
- **gdbstub:** servidor de QEMU que permite a GDB detener la CPU emulada, leer y modificar registros y memoria.
- **Harness:** programa que automatiza las ejecuciones del experimento y registra sus resultados.
- **`-icount`:** modo de QEMU en el que el reloj virtual avanza con cada instrucción ejecutada, lo que hace deterministas las medidas de tiempo.
- **Salto de instrucción:** modelo de fallo en el que una instrucción no se ejecuta.
- **SysTick:** temporizador del sistema de los Cortex-M, usado por `pqm4` para medir tiempos.

### Anexo C. Registro de uso de IA

Se adjuntan `docs/assets/prompts.md` (7–11 de noviembre) y `docs/assets/registro-ia-diciembre.md` (5–11 de diciembre).
