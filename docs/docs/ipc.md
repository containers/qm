# Setting up IPC

## Table of Contents

1. [Setting up IPC](#setting-up-ipc)

   1.1 [ASIL to QM IPC](#example-asil-to-qm-app)
   - [`/etc/systemd/system/ipc_server.socket`](#etcsystemdsystemipc_serversocket)
   - [`/etc/qmc/containers/systemd/ipc_client.container`](#etcqmccontainerssystemdipc_clientcontainer)
   - [`/etc/containers/systemd/ipc_server.container`](#etccontainerssystemdipc_servercontainer)
   - [`/etc/qmc.conf.d/50-ipc.conf`](#etcqmcconfd50-ipcconf)

   1.2 [QM to QM IPC](#example-qm-to-qm-app)
   - [`/etc/qmc/containers/systemd/ipc_client.container`](#qm-to-qm-client)
   - [`/etc/qmc/containers/systemd/ipc_server.container`](#etcqmccontainerssystemdipc_servercontainer)

---

In systems where **Automotive Safety Integrity Level (ASIL)** and **Quality Management (QM)**
components coexist, strict separation is enforced to maintain safety and security boundaries via
**SELinux (Security-Enhanced Linux)**, which labels processes and files with security contexts
to control their interactions.

**IPC (Inter-Process Communication)** between ASIL and QM components must be tightly controlled.
To comply with SELinux policies and avoid permission denials, any socket-based communication
between ASIL and QM domains should be established in the dedicated directory such as /run/ipc
with ipc_var_run_t file context. It serves as a secure bridge for cross-domain communication
while maintaining SELinux isolation.

On the other hand, **IPC between QM services** (e.g., two services or containers within the same QM domain)
can occur as well. Since these components share the same SELinux type and context, they are allowed to
communicate using standard Unix domain sockets located in /run. This approach simplifies internal QM
communication relies on container IPC without compromising the system's overall security posture. Such communication
can be orchestrated also using container orchestration patterns like **.pod (Podman pod definitions)** or
**.kube (Kubernetes pod manifests)**, which group related services in shared namespaces to support efficient
IPC within the same trust boundary.

## Example ASIL to QM app
<!-- markdownlint-disable MD024 -->
### /etc/systemd/system/ipc_server.socket

```console
[Unit]
Description=IPC Server Socket for asil-to-qm
[Socket]
ListenStream=%t/ipc/ipc.socket
SELinuxContextFromNet=yes

[Install]
WantedBy=sockets.target
```

### /etc/qmc/containers/systemd/ipc_client.container

``` console
[Unit]
Description=Demo client service container (asil-to-qm)
[Container]
Image=quay.io/username/ipc-demo/ipc_client:latest
Network=none
Environment=SOCKET_PATH=/run/ipc/ipc.socket
Volume=/run/ipc/:/run/ipc/
SecurityLabelType=qmc_container_ipc_t
[Service]
Restart=always
[Install]
WantedBy=multi-user.target
```

### /etc/containers/systemd/ipc_server.container

```console
[Unit]
Description=Demo server service container (asil-to-qm)
Requires=ipc_server.socket
After=ipc_server.socket
[Container]
Image=quay.io/username/ipc-demo/ipc_server
Network=none
Environment=SOCKET_PATH=/run/ipc/ipc.socket
Volume=/run/ipc/:/run/ipc/
SecurityLabelType=ipc_t
[Service]
Restart=always
Type=notify
[Install]
WantedBy=multi-user.target
```

### /etc/qmc.conf.d/50-ipc.conf

```json
{"mounts": [{"source": "/run/ipc", "destination": "/run/ipc"}]}
```

Order the host socket before qmc with
`/etc/systemd/system/qmc.service.d/50-ipc.conf`:

```ini
[Unit]
Requires=ipc_server.socket
After=ipc_server.socket
```

Run `systemctl daemon-reload` and restart `qmc.service` after configuring both.
Keep the directory's `ipc_var_run_t` label; adding a bind mount does not grant
new SELinux permissions.

## Example QM to QM app

### QM to QM client

`/etc/qmc/containers/systemd/ipc_client.container`:

```console
[Unit]
Description=Demo client service container
Requires=ipc_server.service
After=ipc_server.service

[Container]
Image=quay.io/username/ipc-demo/ipc_client:latest
Network=none
Volume=/run/ipc.socket:/run/ipc.socket
SecurityLabelLevel=s0:c1,c2
[Service]
Restart=always
[Install]
WantedBy=multi-user.target
```

### /etc/qmc/containers/systemd/ipc_server.container

```console
[Unit]
Description=Demo server service container
[Container]
Image=quay.io/username/ipc-demo/ipc_server:latest
Network=none
Volume=/run/:/run/
SecurityLabelLevel=s0:c1,c2
[Service]
Restart=always
Type=notify
[Install]
WantedBy=multi-user.target
```

<!-- markdownlint-disable MD024 -->
