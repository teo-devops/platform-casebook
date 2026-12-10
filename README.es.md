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
- **Backups:** el destino de Velero es un dominio de fallo propio: hardware dedicado, un S3 mantenido (MinIO community se archivó en abril de 2026; alternativas como SeaweedFS o Garage) y una segunda copia inmutable fuera del sitio. El laboratorio mide el restore con Velero 1.19 y SeaweedFS.
- **Auditoría:** siete defectos corregidos antes de ejecutar. Entre ellos, el manifiesto oficial de Longhorn devolvía la StorageClass a 3 réplicas, se drenaba antes de evacuar las réplicas y el backup cubría 4 de los 7 namespaces con datos.

Informe completo (en inglés): [docs/cases/0001-scale-in-and-cp-only-upgrade/README.md](docs/cases/0001-scale-in-and-cp-only-upgrade/README.md).
Material de formación con diagramas: [guide.html](docs/cases/0001-scale-in-and-cp-only-upgrade/guide.html).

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
