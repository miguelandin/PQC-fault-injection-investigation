# Estado del arte y comparativa (borrador — Bloque C1/C2)

> Borrador en texto plano para la memoria final. Rev. 08/12/2026.

## 2. Estado del arte

### 2.1 Ataques de fallo sobre firmas basadas en retículos

La sensibilidad de las firmas basadas en retículos a la inyección de fallos se conoce desde antes de la estandarización. Bindel, Buchmann y Krämer [1] analizaron BLISS, ring-TESLA y GLP y mostraron, entre otros, que anular el desafío c o saltar las comprobaciones de la verificación permite aceptar firmas inválidas sin conocer la clave secreta.

La primera línea práctica sobre `pqm4` la abrieron Ravi et al. [3], que con inyección electromagnética y el modelo de salto de instrucción en Cortex-M4 atacaron Kyber, NewHope, Frodo y Dilithium con muy pocos fallos. Bruinderink y Pessl [2] y Ravi et al. [4] explotaron el determinismo de la firma de Dilithium para recuperar la clave. Estos trabajos se centran en la generación de claves y en la firma.

La verificación recibió menos atención hasta Calle Viera, Berzati y Heydemann [5]. Explican que los ataques a la verificación suelen apuntar a la comparación final, que en dispositivos seguros se implementa con cuidado, y por eso estudian la parte algebraica: analizan la verificación en C de Dilithium con modelos de salto, inversión de test, aleatorización y puesta a cero, y proponen falsificar firmas sin la clave secreta atacando el cálculo de c·t1·2^d. Validan los escenarios a nivel algorítmico (versiones modificadas de Dilithium en Python), no sobre un binario concreto, y proponen contramedidas.

Garipay [6] llevó esta línea a hardware real: con fallos de voltaje sobre microcontroladores Cortex-M (STM32F417) ejecutando `pqm4`, XMSS y SPHINCS+, consiguió que la verificación aceptara firmas falsificadas, en Dilithium omitiendo el cálculo de c·t1·2^d y en las firmas hash saltando pasos del checksum de WOTS+.

### 2.2 Contexto: la migración a ML-DSA

NIST publicó FIPS 204 (ML-DSA, derivado de CRYSTALS-Dilithium) el 13 de agosto de 2024 [8]. La migración ya ha llegado a funciones de raíz de confianza como el arranque seguro (OpenTitan, Caliptra 2.0), donde la verificación de firma es la única barrera entre un firmware legítimo y uno manipulado. Aumasson [9] sitúa el Q-Day hacia 2040, pero recuerda que el riesgo de cosechar ahora y descifrar después obliga a migrar ya. Eso implica desplegar implementaciones nuevas, todavía poco auditadas frente a ataques físicos. La plataforma de referencia para ML-DSA en Cortex-M4 es `pqm4` [10], un marco de pruebas y benchmarking, no una librería endurecida.

### 2.3 Emulación para la evaluación de fallos

Simular fallos en un emulador no es nuevo. ARCHIE [7] es un marco de código abierto basado en QEMU que simula fallos transitorios y permanentes en instrucciones, RAM, flash y registros, independiente de la arquitectura. Su motivación es la misma que la de este trabajo: la inyección física exige mucha preparación e inspección manual.

### 2.4 Hueco y aportación de este trabajo

El trabajo previo sobre la verificación de ML-DSA es analítico, validado a nivel algorítmico [5], o exige equipamiento físico y una calibración no determinista [6]. Las herramientas de emulación genéricas existen [7], pero no hemos encontrado su aplicación publicada a la verificación de ML-DSA de `pqm4`.

Aportaciones:

1. Harness determinista QEMU + GDB, de coste cero, aplicado al binario real de `crypto_sign_verify` de ML-DSA-44 (`pqm4`, `m4f`), con barrido completo de la función (173 instrucciones con gcc 13.2; 174 con gcc 16.2) y resultados equivalentes con ambos compiladores.
2. Evidencia empírica de que en `pqm4` la comparación final no está protegida: un solo fallo en el punto de decisión basta para aceptar una firma alterada (salto de instrucción y corrupción de `r0`), mientras que un solo fallo dentro del bucle de comparación no basta. [5] asume que esa comparación se protege en dispositivos seguros; el código de referencia no lo hace.
3. Un segundo punto explotable dependiente del escenario: saltar una instrucción antes de `unpack_sig_c` hace que se lea una c̃ válida residual en la pila. No lo hemos encontrado descrito en las referencias revisadas.
4. Una base reproducible para evaluar contramedidas de software antes de invertir en validación física.

Límite: el punto explotado es la comprobación final, no el escenario c·t1·2^d de [5] y [6]. Este trabajo no reproduce ese ataque.

## Tabla 1 — Trabajo previo frente a este trabajo

| Trabajo | Plataforma | Medio del fallo | Fase / punto atacado | Coste | Reproducibilidad | Resultado |
|---|---|---|---|---|---|---|
| Ravi et al. [3] | Cortex-M4 físico (pqm4) | EM, salto de instrucción | Generación de claves / firma | Alto (banco EMFI) | Baja (equipo y calibración) | Recuperación de clave con pocos fallos |
| Calle Viera et al. [5] | Referencia en C; validación algorítmica en Python | Salto, inversión de test, aleatorización, cero | Verificación: c·t1·2^d | Bajo | Media (nivel algorítmico, no binario) | Falsificación sin clave + contramedidas |
| Garipay [6] | STM32F417 / Cortex-M físico | Voltaje (glitch) | Verificación: c·t1·2^d (Dilithium), checksum WOTS+ | Medio-alto | Baja (no determinista) | Firmas falsificadas aceptadas en hardware real |
| ARCHIE [7] | QEMU, multiarquitectura | Simulado | Genérico (ejemplo con AES) | Nulo | Alta | Marco de simulación de fallos |
| Este trabajo | QEMU mps2-an386 (Cortex-M4), pqm4 m4f | Simulado vía GDB: salto de instrucción, corrupción de registro | Verificación ML-DSA-44: decisión final + barrido completo | Nulo | Alta (determinista, 2 compiladores) | Firma alterada aceptada (2 técnicas) + punto residual en pila |

## Referencias (formato IEEE)

[1] N. Bindel, J. Buchmann y J. Krämer, "Lattice-Based Signature Schemes and Their Sensitivity to Fault Attacks", en *Proc. FDTC*, 2016, pp. 63–77.

[2] L. Groot Bruinderink y P. Pessl, "Differential Fault Attacks on Deterministic Lattice Signatures", *IACR TCHES*, vol. 2018, n.º 3, pp. 21–43, 2018.

[3] P. Ravi, D. B. Roy, S. Bhasin, A. Chattopadhyay y D. Mukhopadhyay, "Number 'Not Used' Once - Practical Fault Attack on pqm4 Implementations of NIST Candidates", en *Proc. COSADE*, 2019.

[4] P. Ravi, M. P. Jhanwar, J. Howe, A. Chattopadhyay y S. Bhasin, "Exploiting Determinism in Lattice-based Signatures: Practical Fault Attacks on pqm4 Implementations of NIST Candidates", en *Proc. AsiaCCS*, 2019.

[5] A. Calle Viera, A. Berzati y K. Heydemann, "Fault Attacks Sensitivity of Public Parameters in the Dilithium Verification", en *Proc. CARDIS*, 2023. Cryptology ePrint Archive 2023/1796.

[6] F. Garipay, "Bypassing PQC Signature Verification with Fault Injection", Black Hat USA, 2025.

[7] F. Hauschild, K. Garb, L. Auer, B. Selmke y J. Obermaier, "ARCHIE: A QEMU-Based Framework for Architecture-Independent Evaluation of Faults", en *Proc. FDTC*, 2021, pp. 20–30, doi: 10.1109/FDTC53659.2021.00013.

[8] NIST, "Module-Lattice-Based Digital Signature Standard", FIPS 204, ago. 2024, doi: 10.6028/NIST.FIPS.204.

[9] J.-P. Aumasson, "Post-Quantum Cryptography: A Realistic Guide to Manage the Transition", Black Hat Asia, 2026.

[10] M. J. Kannwischer, J. Rijneveld, P. Schwabe y K. Stoffelen, "pqm4: Testing and Benchmarking NIST PQC on ARM Cortex-M4", Cryptology ePrint Archive 2019/844, 2019.
