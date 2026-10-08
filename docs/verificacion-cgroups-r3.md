# Verificación de cgroups para el esquema de medición (R3)

Verificación de solo lectura, 5 oct 2026, sobre la revisión `a7eb59b`. Su objetivo era
establecer qué contadores de CPU y memoria expone el kernel para cada contenedor y si pueden
leerse sin privilegios, como base de las decisiones de métricas de R3 (entradas 18 y 20 de
`decisiones-pendientes.md`). **No es una medición:** es una lectura única, sin carga, y sus
cifras no sirven para comparar versiones.

Las secciones 1 a 5 reproducen sin cambios el reporte de la sesión que la ejecutó, a partir de
su resumen. La sección 6 se añadió en el chat de R3.

---

Los cinco archivos existen en los ocho contenedores y se leen desde el host sin privilegios. Los dos despliegues están bajados y el repositorio quedó sin cambios en `a7eb59b`.

## 1. Host y Docker

| Dato | Salida literal |
|---|---|
| `stat -fc %T /sys/fs/cgroup` | `cgroup2fs` |
| `mount \| grep cgroup` | `cgroup2 on /sys/fs/cgroup type cgroup2 (rw,nosuid,nodev,noexec,relatime,nsdelegate,memory_recursiveprot)` |
| `/sys/fs/cgroup/cgroup.controllers` | `cpuset cpu io memory hugetlb pids rdma misc dmem` |
| `docker info` | `CgroupVersion=2 CgroupDriver=systemd ServerVersion=29.8.1 Runtime=runc` |
| Contexto de Docker | `default`, `unix:///var/run/docker.sock` (no Docker Desktop) |
| Kernel / Compose | `7.0.0-34-generic` / `v5.5.1` |

El host usa cgroups v2 (jerarquía unificada) y Docker usa el driver `systemd`.

## 2. Ubicación y permisos

Cada contenedor tiene su cgroup en `/sys/fs/cgroup/system.slice/docker-<id completo>.scope/`. Leí todo desde el host como `uid=1000(apc)`, sin `sudo`.

| Archivo | Existe (8 de 8) | Permisos | Lectura sin privilegios |
|---|---|---|---|
| `cpu.stat` | sí | `-r--r--r-- root root` | sí |
| `cpu.max` | sí | `-rw-r--r-- root root` | sí |
| `memory.current` | sí | `-r--r--r-- root root` | sí |
| `memory.max` | sí | `-rw-r--r-- root root` | sí |
| `memory.stat` | sí | `-r--r--r-- root root` | sí |

No probé la lectura desde dentro del contenedor.

## 3. Campos presentes

Los nombres de campo son los mismos en los ocho contenedores.

- **`cpu.stat`** (10 campos): `usage_usec`, `user_usec`, `system_usec`, `nice_usec`, `core_sched.force_idle_usec`, `nr_periods`, `nr_throttled`, `throttled_usec`, `nr_bursts`, `burst_usec`.
- **`cpu.max`**: una línea con dos valores, `max 100000`, en los ocho.
- **`memory.current`**: un entero, en bytes.
- **`memory.max`**: una línea, `max`, en los ocho.
- **`memory.stat`** (72 campos): `anon`, `file`, `kernel`, `kernel_stack`, `pagetables`, `sec_pagetables`, `percpu`, `sock`, `vmalloc`, `shmem`, `zswap`, `zswapped`, `file_mapped`, `file_dirty`, `file_writeback`, `swapcached`, `anon_thp`, `file_thp`, `shmem_thp`, `inactive_anon`, `active_anon`, `inactive_file`, `active_file`, `unevictable`, `slab_reclaimable`, `slab_unreclaimable`, `slab`, `workingset_refault_anon`, `workingset_refault_file`, `workingset_activate_anon`, `workingset_activate_file`, `workingset_restore_anon`, `workingset_restore_file`, `workingset_nodereclaim`, `pgdemote_kswapd`, `pgdemote_direct`, `pgdemote_khugepaged`, `pgdemote_proactive`, `pgpromote_success`, `pgscan`, `pgsteal`, `pswpin`, `pswpout`, `pgscan_kswapd`, `pgscan_direct`, `pgscan_khugepaged`, `pgscan_proactive`, `pgsteal_kswapd`, `pgsteal_direct`, `pgsteal_khugepaged`, `pgsteal_proactive`, `pgfault`, `pgmajfault`, `pgrefill`, `pgactivate`, `pgdeactivate`, `pglazyfree`, `pglazyfreed`, `swpin_zero`, `swpout_zero`, `zswpin`, `zswpout`, `zswpwb`, `thp_fault_alloc`, `thp_collapse_alloc`, `thp_swpout`, `thp_swpout_fallback`, `numa_pages_migrated`, `numa_pte_updates`, `numa_hint_faults`.

## 4. Salida literal por contenedor

Lectura única, unos 15 segundos después de `up -d`, sin carga. De `memory.stat` muestro aquí los campos con valor distinto de cero más `sock` y `shmem`; el resto vale `0` en los ocho contenedores salvo los que aparecen en la tabla.

### Versión REST

`cpu.stat`:

| Campo | orchestrator | catalog | inventory | pricing |
|---|---|---|---|---|
| `usage_usec` | 7396680 | 6736290 | 7017855 | 6885604 |
| `user_usec` | 7069955 | 6382014 | 6699865 | 6543829 |
| `system_usec` | 326724 | 354275 | 317990 | 341774 |
| `nice_usec` | 0 | 0 | 0 | 0 |
| `core_sched.force_idle_usec` | 0 | 0 | 0 | 0 |
| `nr_periods` | 0 | 0 | 0 | 0 |
| `nr_throttled` | 0 | 0 | 0 | 0 |
| `throttled_usec` | 0 | 0 | 0 | 0 |
| `nr_bursts` | 0 | 0 | 0 | 0 |
| `burst_usec` | 0 | 0 | 0 | 0 |

`cpu.max`, `memory.current`, `memory.max`:

| Archivo | orchestrator | catalog | inventory | pricing |
|---|---|---|---|---|
| `cpu.max` | `max 100000` | `max 100000` | `max 100000` | `max 100000` |
| `memory.current` | 242028544 | 226340864 | 265158656 | 222781440 |
| `memory.max` | `max` | `max` | `max` | `max` |

`memory.stat`:

| Campo | orchestrator | catalog | inventory | pricing |
|---|---|---|---|---|
| `anon` | 216199168 | 201822208 | 202686464 | 202395648 |
| `file` | 22626304 | 21540864 | 59527168 | 17489920 |
| `kernel` | 2875392 | 2748416 | 2916352 | 2666496 |
| `kernel_stack` | 753664 | 720896 | 671744 | 671744 |
| `pagetables` | 1024000 | 966656 | 966656 | 987136 |
| `percpu` | 7832 | 7832 | 7832 | 7832 |
| `sock` | 0 | 0 | 0 | 0 |
| `vmalloc` | 12288 | 12288 | 12288 | 12288 |
| `shmem` | 0 | 0 | 0 | 0 |
| `file_mapped` | 1007616 | 1159168 | 23695360 | 36864 |
| `file_dirty` | 69632 | 61440 | 94208 | 69632 |
| `inactive_anon` | 0 | 0 | 0 | 0 |
| `active_anon` | 216182784 | 201822208 | 202678272 | 202256384 |
| `inactive_file` | 21172224 | 19865600 | 22007808 | 17477632 |
| `active_file` | 1454080 | 1675264 | 37511168 | 4096 |
| `slab_reclaimable` | 288000 | 281272 | 527088 | 255992 |
| `slab_unreclaimable` | 779680 | 748520 | 719424 | 718024 |
| `slab` | 1067680 | 1029792 | 1246512 | 974016 |
| `pgfault` | 89988 | 85989 | 82777 | 82871 |
| `pgmajfault` | 11 | 20 | 396 | 1 |

### Versión gRPC

`cpu.stat`:

| Campo | orchestrator | catalog | inventory | pricing |
|---|---|---|---|---|
| `usage_usec` | 7191288 | 5395513 | 5360949 | 5395485 |
| `user_usec` | 6838342 | 5118845 | 5067913 | 5119413 |
| `system_usec` | 352946 | 276667 | 293035 | 276071 |
| `nice_usec` | 0 | 0 | 0 | 0 |
| `core_sched.force_idle_usec` | 0 | 0 | 0 | 0 |
| `nr_periods` | 0 | 0 | 0 | 0 |
| `nr_throttled` | 0 | 0 | 0 | 0 |
| `throttled_usec` | 0 | 0 | 0 | 0 |
| `nr_bursts` | 0 | 0 | 0 | 0 |
| `burst_usec` | 0 | 0 | 0 | 0 |

`cpu.max`, `memory.current`, `memory.max`:

| Archivo | orchestrator | catalog | inventory | pricing |
|---|---|---|---|---|
| `cpu.max` | `max 100000` | `max 100000` | `max 100000` | `max 100000` |
| `memory.current` | 256106496 | 170299392 | 165670912 | 160907264 |
| `memory.max` | `max` | `max` | `max` | `max` |

`memory.stat`:

| Campo | orchestrator | catalog | inventory | pricing |
|---|---|---|---|---|
| `anon` | 230612992 | 153096192 | 148103168 | 143523840 |
| `file` | 22642688 | 14729216 | 15155200 | 14729216 |
| `kernel` | 2809856 | 2404352 | 2412544 | 2359296 |
| `kernel_stack` | 671744 | 589824 | 589824 | 573440 |
| `pagetables` | 1036288 | 839680 | 831488 | 819200 |
| `percpu` | 7832 | 7832 | 7832 | 7832 |
| `sock` | 0 | 0 | 0 | 0 |
| `vmalloc` | 12288 | 12288 | 12288 | 12288 |
| `shmem` | 0 | 0 | 0 | 0 |
| `file_mapped` | 176128 | 110592 | 180224 | 110592 |
| `file_dirty` | 40960 | 36864 | 36864 | 36864 |
| `inactive_anon` | 0 | 0 | 0 | 0 |
| `active_anon` | 230612992 | 153096192 | 148103168 | 143519744 |
| `inactive_file` | 22532096 | 14729216 | 15089664 | 14729216 |
| `active_file` | 110592 | 0 | 65536 | 0 |
| `slab_reclaimable` | 309032 | 268296 | 279536 | 266808 |
| `slab_unreclaimable` | 751968 | 676320 | 677968 | 664904 |
| `slab` | 1061000 | 944616 | 957504 | 931712 |
| `pgfault` | 94020 | 73706 | 70468 | 70341 |
| `pgmajfault` | 2 | 0 | 3 | 0 |

## 5. Decisiones que tomé por mi cuenta

- **No reconstruí las imágenes.** Usé `up -d` sin el `build` previo que indica el README, con las imágenes del 30 de septiembre, para no reemplazarlas en una verificación que solo mira archivos de cgroup.
- **Los contenedores no arrancaron en las mismas condiciones.** Los cuatro de REST se crearon nuevos; los cuatro de gRPC ya existían detenidos desde hace tres días y `up -d` los reinició.
- **Esos contenedores gRPC detenidos ya no existen.** El `down` final los eliminó, junto con las dos redes; las ocho imágenes siguen ahí.
- **Leí desde el host**, para no ejecutar ningún proceso dentro de los contenedores.

---

## 6. Comprobaciones posteriores (chat de R3)

**Los componentes de `memory.stat` suman `memory.current`.** En los ocho contenedores,
`anon + file + kernel + sock` coincide con `memory.current`, con una diferencia máxima de
320 KiB sobre totales de 150 a 250 MiB. El reparto es, por tanto, completo.

| Contenedor | `memory.current` (MiB) | `anon + file + kernel + sock` (MiB) | Diferencia (KiB) |
|---|---|---|---|
| REST orchestrator | 230,82 | 230,50 | 320 |
| REST catalog | 215,86 | 215,64 | 224 |
| REST inventory | 252,88 | 252,85 | 28 |
| REST pricing | 212,46 | 212,24 | 224 |
| gRPC orchestrator | 244,24 | 244,20 | 40 |
| gRPC catalog | 162,41 | 162,34 | 68 |
| gRPC inventory | 158,00 | 158,00 | 0 |
| gRPC pricing | 153,45 | 153,17 | 288 |

**`file` no es una propiedad del protocolo.** Los tres workers REST ejecutan el mismo código
sobre la misma imagen, y `file` vale 56,8 MiB en inventory frente a 20,5 MiB en catalog y
16,7 MiB en pricing. Excluir solo la caché inactiva no lo corrige: `active_file` vale 35,8 MiB
en inventory. *Hipótesis, no comprobada:* el kernel carga cada página de la caché de archivos
al cgroup que la lee primero, y las ocho imágenes comparten las capas de la JRE; el
`file_mapped` de inventory (22,6 MiB, frente a menos de 1,2 MiB en los demás) y sus 396 fallos
de página mayores (frente a 20 o menos) son compatibles con esa explicación.

**La CPU solo puede medirse como diferencia.** `usage_usec` acumula desde la creación del
contenedor: a unos 15 s del arranque, sin carga, cada contenedor había consumido entre 5,36 y
7,40 s de CPU.

**Sin cuota de CPU no hay estrangulamiento.** `cpu.max` vale `max 100000` en los ocho
contenedores, y `nr_periods`, `nr_throttled` y `throttled_usec` valen cero. Tendrán valores
cuando WP 4.1 fije la cuota (entrada 5).

**Pendiente para R4.** Con `sock` en cero no puede saberse si `kernel` ya lo incluye. Bajo
carga, la suma de los cuatro componentes debe seguir igualando a `memory.current`; si la supera,
`sock` está contenido en `kernel` y se contaría dos veces.

**Errata del reporte.** La sección 3 dice «72 campos», pero su lista enumera 70. El texto del
reporte se conserva sin cambios; el número correcto es 70, el de la lista. Tres cgroups del host
leídos después, sin levantar contenedores, tienen los mismos 70 campos en el mismo orden.
