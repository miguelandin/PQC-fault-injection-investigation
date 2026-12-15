REGISTRO DE USO DE IA — Investigación PQC Fault Injection (entrega final)
Asignatura: Técnicas y Metodologías de Investigación en Ciberseguridad
Herramienta de IA: Claude (Anthropic), en un proyecto de claude.ai con entorno de ejecución Linux
Continuación de prompts.md (7-11 de noviembre). Todas las horas en hora de Madrid.

== 2026-12-05 ==
- 20:00  Plan de trabajo de la entrega final (docs/plan-final.md): bloques A-F y limite de
         tiempo para el intento sobre ML-DSA real (hora de corte: 8/12, 20:00).
         Tareas con IA: propuesta del plan. Decision del alumno: aceptarlo.

== 2026-12-06 ==
- 23:14  B1: localizacion de la verificacion en pqm4 (commit 0dd10ee): implementacion m4f,
         crypto_sign_verify_ctx (sign.c 274-372), punto de decision en el bucle c != c2
         (366-368) y dependencias necesarias para compilar.
         Tareas con IA: lectura y analisis del codigo de pqm4.

== 2026-12-07 ==
- 18:04  Fase B completada en el entorno de la IA (gcc 13.2.1, QEMU 8.2.2, GDB 15.1):
         ML-DSA-44 compilado con la plataforma mps2-an386 de pqm4; fi_target.c, build.sh e
         inject.py generados por la IA. Base RECHAZADA; T1 y T2 ACEPTADA; T3 RECHAZADA;
         barrido de 173 instrucciones con 2 ACEPTADA (0x4dd0 y 0x4c9e).
         Tareas con IA: codigo, ejecucion de la campaña, analisis y README.
         Verificacion: baseline sin falsos positivos; ejecucion repetida.
- 23:10  El alumno reproduce la campaña en su equipo (Arch Linux, gcc 16.2): mismas
         instrucciones explotables con otras direcciones (0x4d6c y 0x4c36). Sube codigo y
         evidencias al repositorio (commit 8eeadd0).
         Verificacion: reproduccion independiente con otro compilador y otro equipo.

== 2026-12-08 ==
- 19:00  Bloque C1-C2: borrador del estado del arte y tabla comparativa. Busqueda y
         verificacion de 10 referencias contra fuentes primarias (IACR ePrint, DOI, NIST,
         PDF de CARDIS 2023); corregida la atribucion de Bindel et al. (BLISS, ring-TESLA y
         GLP, no Dilithium); formato IEEE.
         Verificacion del alumno: datos de la charla de Garipay contrastados con el video.
- 20:25  Comprobacion de los resultados de la Fase B en el repositorio contra los CSV;
         unificada la terminologia (CRASH). Actualizacion del CHANGELOG.

== 2026-12-10 ==
- 17:06  Fase C: diseño e implementacion de las contramedidas (sign_hardened.c, versiones
         v1 a v3, y doble verificacion en el llamador), ampliacion de inject.py (--call,
         --branch, --jobs) y campañas con gcc 13.2.1. Las versiones v1 y v2 resultaron
         explotables en el barrido; la v3 no. Coste medido con QEMU -icount.
         Decision del alumno: incluir una contramedida medida, con limite de tiempo.
         Tareas con IA: diseño, codigo, ejecucion y analisis.
- 17:53  El alumno reproduce H0, H1, H2 y H2 con fallo en la 2.a verificacion con gcc 16.2
         en su equipo (results/gcc16): mismas conclusiones.
- 18:10  Borrador de C3-C5 (impacto organizacional, gobernanza y recomendaciones).
         Verificacion: CNSA 2.0 contrastado con varias fuentes; descartada una referencia
         que no se pudo verificar.

== 2026-12-11 ==
- 14:34  Memoria final. Revision de todas las evidencias del repositorio (commit bc1acf6):
         * detectado que el barrido de la Fase C omitia la ultima instruccion de cada
           funcion (P9); corregido inject.py y repetida la campaña completa con gcc 13.2.1
           (nuevo campana.sh);
         * pruebas de robustez con otros mensajes y bytes alterados (nuevo robustez.sh);
         * barrido de la decision del llamador en H2 (nueva opcion --func);
         * comprobaciones con GDB: contenido de la pila en 0x4c9e y bytes coincidentes
           entre c~ y c~'; tercera ejecucion del barrido de H0 identica a las anteriores.
         Busqueda bibliografica adicional: incorporado Kelassery Valsaraj y Ravi (ePrint
         2025/2009); verificadas las paginas de Bindel et al. (FDTC 2016) y Ravi et al.
         (COSADE 2019).
         Redaccion de la memoria final a partir de los borradores validados y de los CSV.
         Tareas con IA: codigo, ejecucion, analisis y redaccion.
         Verificacion: cifras recalculadas con scripts a partir de los CSV.

== 2026-12-12 ==
- 21:52  Revision de la memoria final por el alumno (lectura completa, 1 h 15 min) con
         preguntas y propuestas de cambio. Claude responde a las dudas y evalua cada propuesta:
         aplica las que mejoran el texto y explica por que no aplica las demas.
         Decisiones del alumno: estilo impersonal, enlaces a la rama main, portada de U-tad y
         no repetir en su equipo las pruebas que solo se ejecutaron en la nube.
- 22:30  Memoria final en LaTeX (docs/paper/): reescritura con las propuestas aceptadas,
         glosario, enlaces al repositorio y codigo en lugar de numeros de linea. Correcciones
         detectadas en la relectura: el punto 0x4c9e se debe a un desafio valido residual, no a
         un 0; la variacion entre ejecuciones con gcc 16.2 son dos instrucciones (una de sin
         veredicto a RECHAZADA y otra de CRASH a TIMEOUT). Problemas renumerados: el error del
         barrido pasa de P9 a P8.
         Tareas con IA: redaccion, maquetacion LaTeX y compilacion.
         Verificacion: cifras recalculadas con scripts a partir de los CSV de las Fases B y C
         (gcc 13.2.1, gcc16 y robustez); enlaces del PDF comprobados contra el arbol del
         repositorio; PDF recompilado desde cero con pdflatex.
- 23:00  Comprobacion de los 30 enlaces del PDF contra la nueva estructura del repositorio
         (commit f31a830): ninguno roto; dos rutas en texto no coincidian (plan-final.md y el
         borrador de la memoria). El alumno mueve los ficheros (commit 0dbf368).
         Tareas con IA: comprobacion automatica de enlaces y rutas.

== 2026-12-13 ==
- 20:15  Bloque E: propuesta de guion de la presentacion (14 diapositivas, 15 min) con el
         reparto de tiempos y lo que se dice en cada una.
         Decisiones del alumno: quitar la diapositiva de cambios de objetivo; mantener la de
         lecciones del endurecimiento con un enfoque de solucion ("que hace falta para que
         funcione") en lugar de "lecciones incomodas"; demo grabada corta (1:30-2 min) en
         lugar de en directo.
         Tareas con IA: propuesta de guion y de estructura.
- 20:40  Presentacion (13 diapositivas) montada por la IA a partir del guion validado:
         textos, tablas, notas del ponente con tiempos y reutilizacion de la figura 5 de la
         memoria.
         Decision del alumno: quitar la fecha de la portada.
         Tareas con IA: redaccion de las diapositivas y maquetacion.
         Verificacion: cifras tomadas de los resultados de las Fases B y C y de la memoria
         (2/173, 0/235, +0,05 %, +192 B, x2,00, direcciones de gcc 13.2.1 y gcc 16.2);
         revision visual de las diapositivas por el alumno.
         Tareas sin IA: grabacion de la demo en el equipo del alumno (Arch Linux), ensayos
         cronometrados y exposicion en clase.

== 2026-12-14 ==
- 16:26  Presentacion recortada a unos 10 minutos a peticion del alumno: se elimina la
         diapositiva "por que ahora" (su idea pasa a una linea en la del problema) y se
         acortan las notas del ponente con nuevos tiempos.
         Tareas con IA: reestructuracion y redaccion de las notas.

== 2026-12-15 ==
- 16:49  Guion de la demo grabada: ordenes de inject.py para H0 y H2 (sin --sweep, salida en
         /tmp para no sobrescribir resultados) y que narrar. En la diapositiva de la demo se
         cambia la direccion 0x4dd0 por la instruccion (mov r5,#-1), porque con gcc 16.2 la
         direccion es otra.
         Tareas con IA: guion de la demo. Tareas sin IA: grabacion y edicion del video.
- 17:16  Ayuda para recompilar en el equipo del alumno: el submodulo pqm4 no estaba
         inicializado; se indican las ordenes para inicializarlo y compilar la plataforma.
- 17:26  Preguntas del alumno para preparar la defensa: que hace el barrido (--sweep y
         --branch), que son T1, T2 y T3, viabilidad fisica de T2, que es fi_H0.elf, por que
         T3 sale RECHAZADA, por que en H2 T1 da CRASH en una de las dos instrucciones
         (coincide con los resultados de gcc 16.2 de results/gcc16) y por que T3 no existe en
         H2. Claude marca como suposicion la causa exacta del CRASH, no trazada con GDB.
         Tareas con IA: explicaciones. Verificacion: contrastadas con los CSV y el README de
         la Fase C.
