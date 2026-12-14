# platform-casebook

**Cambios reales de ingeniería de plataformas (Kubernetes, baremetal, Proxmox, IaC y MLOps) escritos como informes de auditoría y consultoría, con los runbooks y laboratorios para repetirlos.**

> [!NOTE]
> Beta (v0.1.0). El contenido principal está en inglés. Este documento resume cada caso en español.

## Para quién

Dirección técnica (CTO, responsables de plataforma), especialistas SRE y consultores que quieren ver cómo se analiza, se decide, se ensaya y se ejecuta un cambio de infraestructura con riesgo. También sirve como material de formación.

## Caso 0001 · Reducir un clúster Kubernetes en producción y actualizarlo sin drenar ningún nodo restante

Un clúster Kubernetes baremetal compartido cedió dos de sus cinco servidores a virtualización y, en el mismo trimestre, tenía que pasar de 1.30 a 1.33. Sus volúmenes se replican en los discos de los propios workers, así que tras la reducción cada volumen pasa de tres copias a dos.

- **Decisión:** reducir primero y actualizar después solo el control plane, con el almacenamiento en caliente. Así se hacen **2 drains en lugar de 17**. Los kubelets quedan tres versiones por detrás, que es el máximo que permite la política de desfase de versiones.
- **Ensayo:** en un clúster desechable con la misma forma, `kubeadm` 1.32 **reinstaló kube-proxy** junto a Cilium. La solución es `--skip-phases=addon/kube-proxy`.
- **Backups:** dónde aterrizan las copias es otra auditoría, el caso 0002.
- **Auditoría:** siete defectos corregidos antes de ejecutar. Entre ellos, el manifiesto oficial de Longhorn devolvía la StorageClass a 3 réplicas, se drenaba antes de evacuar las réplicas y el backup cubría 4 de los 7 namespaces con datos.

Informe completo (en inglés): [docs/cases/0001-scale-in-and-cp-only-upgrade/README.md](docs/cases/0001-scale-in-and-cp-only-upgrade/README.md).
Material de formación con diagramas: [guide.html](docs/cases/0001-scale-in-and-cp-only-upgrade/guide.html).

## Caso 0002 · Backups de Kubernetes que se pueden restaurar: fuera de un MinIO sin mantenimiento y en su propio dominio de fallo

Velero escribía cada semana en un único MinIO dentro de una VM, a partir de una lista de namespaces mantenida a mano, y nunca se había restaurado nada. Para separar lo que era de ese clúster de lo que era patrón, se puntuaron tres pilas con los mismos ocho criterios: el clúster de producción, las herramientas abiertas de Velero ([Kubernetes-Backup-Tool](https://github.com/teo-devops/Kubernetes-Backup-Tool) con [minIO-docker](https://github.com/teo-devops/minIO-docker)) y las copias de Proxmox Backup Server sobre SeaweedFS de [pve-platform-iac](https://github.com/teo-devops/pve-platform-iac).

- **Patrón:** las pilas de Kubernetes fallan en casi todo y la de Proxmox cumple todo menos una cosa. No es la herramienta: la de Proxmox está escrita como un procedimiento de recuperación y las de Kubernetes, como una instalación.
- **Decisión:** un único S3 mantenido (SeaweedFS) en hardware dedicado para todas las capas, una segunda copia fuera del sitio con object lock que las herramientas de backup no pueden escribir, cobertura de todos los namespaces por defecto, copia diaria y una prueba de restore cada mes.
- **Ensayo:** Velero 1.19 sobre SeaweedFS 4.57: 64 MiB respaldados en 7 s y restaurados en 9 s, con el checksum verificado.
- **Hallazgos:** ocho. Entre ellos, versiones del plugin y del chart que se desalinean, un erasure coding sobre cuatro carpetas de un solo disco y la contraseña por defecto del repositorio de Kopia.

Informe completo (en inglés): [docs/cases/0002-backup-target-and-restore/README.md](docs/cases/0002-backup-target-and-restore/README.md).
Material de formación con diagramas: [guide.html](docs/cases/0002-backup-target-and-restore/guide.html).

## Caso 0003 · Un servidor de notebooks que no arrancaba: el intérprete del sistema y un entorno por proyecto

Un notebook no arrancaba en el IDE: *"System Python packages are read-only"*. Ni el notebook ni Jupyter tenían la culpa: el IDE había abierto una carpeta con 14 proyectos como uno solo, y su intérprete era el Python del sistema operativo, que Ubuntu protege (PEP 668). La auditoría del puesto de trabajo encontró el patrón que hay detrás de casi todos los «en mi portátil funciona» de los equipos de datos.

- **Hallazgos:** ocho. 7 paquetes instalados con `pip --user` en el Python del sistema, una herramienta de uso diario que solo funcionaba gracias a ellos, un entorno compartido sin dueño y 8 referencias a intérpretes que ya no existían.
- **Decisión:** tres capas con un dueño cada una. El Python del sistema no recibe nada; JupyterLab y las herramientas de línea de comandos se instalan una vez y aisladas (`uv tool`); cada proyecto tiene su `.venv` creado con uv desde `pyproject.toml` y un lockfile en Git, registrado como kernel de Jupyter.
- **Ensayo:** el IDE arranca el servidor con el `.venv` del proyecto, el notebook se ejecuta entero, 16 de 16 tests pasan y la herramienta movida mantiene su versión (2.9.0).
- **Para equipos de datos:** el mismo lockfile construye el kernel del notebook, el job de CI y la imagen que ejecutan los pipelines (DataOps), el entrenamiento y el servicio del modelo (MLOps). Incluye un mapa del ecosistema (pandas, Polars, Spark, Airflow, dbt, MLflow, PyTorch, Databricks…) y un guion de vídeo de 5 minutos en español.

Informe completo (en inglés): [docs/cases/0003-python-environments/README.md](docs/cases/0003-python-environments/README.md).
Material de formación con diagramas: [guide.html](docs/cases/0003-python-environments/guide.html).

## Caso 0004 · Los mismos ocho servidores, dos modelos de control: Kubernetes reconciliado para servicios compartidos y VMs en autoservicio para proyectos

Ocho servidores idénticos: cinco forman un clúster Kubernetes compartido sobre bare metal, donde Argo CD despliega cada servicio desde su repositorio; tres forman un clúster Proxmox VE, donde cada desarrollador pide VMs y clústeres k3s por merge request y Terraform y Ansible los construyen desde CI. El caso los compara desde la experiencia de administrarlos, con despliegues de *data spaces* como carga principal.

- **Idea central:** «¿bare metal o Proxmox?» es la pregunta equivocada. La útil es quién necesita cambiar qué y hasta dónde llega un error. Un namespace se puede delegar porque un reconciliador lo mantiene dentro de su valla; la versión de Kubernetes, una CRD o el ingress no, porque son de todos.
- **Decisión:** repartir por radio de impacto. Servicios compartidos y de larga vida, al clúster reconciliado; todo proyecto que necesite cambios a nivel de clúster, a su propia VM o clúster k3s en Proxmox.
- **Hallazgos:** nueve. Los más graves: el aislamiento del clúster compartido existe solo en tiempo de despliegue (sin NetworkPolicies, el controlador aplica como cluster-admin) y, en el lado Proxmox, renombrar un fichero de petición destruye la VM y su disco.
- **GitOps frente a IaC por merge request:** los dos lados tienen Git como fuente de verdad, pero solo Argo CD corrige la deriva; Terraform y Ansible aplican una vez por merge. Hay que llamarlo por su nombre y programar el chequeo de deriva.
- **Plan:** mover dos workers de Kubernetes a Proxmox (5 / 3 → 3 / 5): la memoria asignable a VMs pasa de ~130 a ~215 GiB y el quórum tolera dos caídas.

Informe completo (en inglés): [docs/cases/0004-bare-metal-vs-proxmox/README.md](docs/cases/0004-bare-metal-vs-proxmox/README.md).
Material de formación con diagramas: [guide.html](docs/cases/0004-bare-metal-vs-proxmox/guide.html).

## Caso 0005 · Un agente de IA puede desplegar en la nube, pero las puertas que importan tienen que vivir fuera del agente

AWS permite ahora que un agente de IA (Claude Code, Kiro CLI) despliegue aplicaciones web en AWS Amplify Gen 3: se instala la skill `aws-amplify`, se inicia sesión en la AWS CLI y se le pide «despliega mi app en Amplify y dame la URL de preview». El caso revisa el servicio antes del primer despliegue, desde su documentación, las referencias de la skill y una instalación medida en una estación de trabajo.

- **Idea central:** la documentación pide confirmación para 10 operaciones (producción, borrar un backend con sus bases de datos), pero esa confirmación es una pregunta en el chat; la CLI solo espera `--yes`, que añade el propio agente, y dos de esas operaciones no preguntan nunca.
- **Decisión:** producción en otra cuenta, desplegada solo por un rol de CI desde merges revisados; el agente solo entra en una cuenta sandbox con entornos de preview y alarma de presupuesto.
- **Hallazgos:** siete, dos altos. Además: un error tipográfico en `--app` crea una app nueva con sus roles IAM; la skill se instala en todos los agentes detectados (3 directorios, 7 agentes); un conector de red manda todo el tráfico de salida por la VPC y sin ruta NAT rompe build y backend.
- **Pendiente:** no hay despliegue todavía, así que faltan tiempos, coste y acciones IAM; se añadirán tras el primer preview.

Informe completo (en inglés): [docs/cases/0005-agent-operated-paas/README.md](docs/cases/0005-agent-operated-paas/README.md).
Material de formación con diagramas: [guide.html](docs/cases/0005-agent-operated-paas/guide.html).

## Caso 0006 · Cuándo va directa una VPN mallada: una regla del router convirtió un camino directo en uno por relé

Antes de pasar el acceso de administración del homelab a una VPN mallada (Tailscale), se midió cuándo el tráfico va directo entre dispositivos y cuándo por el relé: dos nodos reales de Tailscale, cada uno detrás de su router Linux con NAT, y un servidor de coordinación propio (Headscale), todo en contenedores, en nueve escenarios de red.

- **Idea central:** con dos NAT «fáciles», lo que decidió fue el propio router: si acepta los paquetes no pedidos dirigidos a él, una sonda temprana del otro lado reserva en conntrack justo el puerto que el nodo necesita, y los nodos se quedan en el relé (0 de 3); si los descarta, van directos en 4–5 s (3 de 3).
- **Medido:** directo en 3 de 9 escenarios; el relé cuesta 41 ms frente a menos de 1 ms directo; un NAT «difícil» basta para quedarse en el relé; un puerto UDP redirigido en un lado lo arregla (13 de 13), con una salvedad tras un cambio de red (5 de 13).
- **Decisión:** VPN mallada para administrar; cada router descarta la entrada no pedida desde internet, comprobado; un puerto UDP redirigido al nodo de casa solo si las redes reales lo piden.
- **Laboratorio:** se ejecuta con un comando, sin cuenta de Tailscale ni nada instalado en el equipo.

Informe completo (en inglés): [docs/cases/0006-nat-traversal-lab/README.md](docs/cases/0006-nat-traversal-lab/README.md).
Material de formación con diagramas: [guide.html](docs/cases/0006-nat-traversal-lab/guide.html).

## Caso 0007 · Una política del tailnet que demuestra sus propias fronteras: 37 tests, probados en nodos reales antes de aplicar nada

Antes de unir el primer dispositivo, la política de acceso de la VPN mallada pasó a Git: denegar por defecto, 8 grants, 7 tags y 37 tests. Cada PR la comprueba en local y con la prueba del propio fabricante, y el merge la aplica. Un laboratorio cargó el mismo fichero en Headscale y probó cada caso con tráfico real entre 9 nodos.

- **Idea central:** los grants solo suman, así que una frontera («la VM expuesta a internet nunca llega a casa») no se puede escribir como regla: tiene que ser un test que haga fallar la política.
- **Medido:** 37 de 37 casos en nodos reales; al ampliar un grant a propósito, los mismos 2 casos fallan en la comprobación local y pasan en los nodos.
- **Decisión:** la Action de GitOps del fabricante (test en el PR, apply en el merge), la consola bloqueada, y una política de arranque para no dejar servidores fuera en el primer apply.
- **Laboratorio:** se ejecuta con un comando, sin cuenta ni nada instalado en el equipo.

Informe completo (en inglés): [docs/cases/0007-tailnet-policy-as-code/README.md](docs/cases/0007-tailnet-policy-as-code/README.md).
Material de formación con diagramas: [guide.html](docs/cases/0007-tailnet-policy-as-code/guide.html).

## Cómo usar el repositorio

```bash
make check      # shellcheck, yamllint, sin Mermaid, sin nombres de clientes, build estricto
make serve      # vista previa de la web
make lab-run    # laboratorio del caso 0001 en kind
```

## Escribir un caso o un artículo nuevo

Todos siguen el mismo formato, y `make check` (también en la CI) lo hace cumplir. El procedimiento
está en la skill [`skills/casebook-post`](skills/casebook-post/SKILL.md), que sirve para Claude Code
o cualquier agente que lea `SKILL.md`: `make new-case`, `make new-post`, `make diagrams` y `make check`.

## Repositorios relacionados

[platform-proxmox](https://github.com/teo-devops/platform-proxmox) · [pve-platform-iac](https://github.com/teo-devops/pve-platform-iac) · [rpi-k3s-homelab](https://github.com/teo-devops/rpi-k3s-homelab)
