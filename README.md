# Topics

- [Topics](#topics)
  - [qmc is a containerized environment for running functional safety Quality Management software](#qmc-is-a-containerized-environment-for-running-functional-safety-quality-management-software)
  - [Breaking changes in 2.0](#breaking-changes-in-20)
  - [qmc SELinux policy](#qmc-selinux-policy)
  - [BlueChi](#bluechi)
  - [RPM building dependencies](#rpm-building-dependencies)
  - [How OOM score adjustment is used in qmc](#how-oom-score-adjustment-is-used-in-qmc)
    - [Priority process of OOM killer in the qmc context](#priority-process-of-oom-killer-in-the-qmc-context)
  - [Contributing to the qmc project](#contributing-to-the-qmc-project)
  - [Realtime](#realtime)
  - [Talks and videos](#talks-and-videos)
  - [RPM mirrors](#rpm-mirrors)
  - [Configuring qmc](#configuring-qmc)
    - [Modifying the `MemoryHigh` variable](#modifying-the-memoryhigh-variable)

## qmc is a containerized environment for running functional safety Quality Management software

The main purpose of the Quality Management (QM) environment is to allow users to configure
an environment that prevents applications and container tools from interfering with
other processes on the system, such as in Automotive Safety Integrity Level (ASIL)
processes and applications. qmc is a specific implementation of the QM concept.
AutoSD is not a certified safety product. In the context of AutoSD, qmc is not
for use in production environments but for research and learning purposes only.

The qmc environment uses containerization tools, such as cgroups, namespaces, and
security isolation, to prevent accidental interference by processes in the qmc.

The qmc partition runs its own version of systemd and Podman to isolate not only the
applications and containers launched by systemd and Podman, but also systemd and
Podman commands themselves.

The `qmc.service` uses `qmc` and crun to start the environment. Use
`systemctl` to manage the qmc partition and `qmc` to interact with it:

```sh
sudo qmc exec -t /bin/bash
qmc inspect
qmc inspect --field rootfs
```

See the [command reference](docs/docs/qmc.md) and
[configuration reference](docs/docs/configuration.md) for configuration files,
command options and examples.

Software installed in the qmc environment under `/usr/lib/qmc/rootfs` is
automatically isolated from the host. To further isolate these processes
from other processes in the qmc, developers can use container tools, such as Podman.

## Breaking changes in 2.0

There are several areas with breaking changes in 2.0:

- Except git repository name and source package name all parts were renamed
  from qm to qmc to make more clear difference between common term QM (Quality
  Management) and this specific solution qmc (quality management container).
- qmc no longer depends on Podman, but directly uses crun. This makes qmc much
  faster to boot and allows much better qmc integration with the host system,
  which was hard to achieve with podman.

The overall idea is unchanged in 2.x, but these are the main differences to
an end user:

- **Renamed installed components:** The binary RPMs are now `qmc` and
  `qmc-integration`. The main service is `qmc.service`, with supporting `qmc-*`
  units. The default rootfs is `/usr/lib/qmc/rootfs`, with writable `/etc/qmc`
  and `/var/qmc` trees and shared files under `/usr/share/qmc`. The SELinux
  module is `qmc`, with `qmc_*` types. The repository and source RPM remain `qm`.
- **JSON configuration:** Container settings now belong in `/etc/qmc.conf`
  or `/etc/qmc.conf.d/*.conf`, replacing the outer-container Quadlet overrides
  and their environment-variable settings. Systemd resource limits and service
  ordering belong in `/etc/systemd/system/qmc.service.d/*.conf`. Use
  `qmc inspect` to view the merged configuration and restart `qmc.service` to
  apply changes. See the [configuration reference](docs/docs/configuration.md).
- **Different launcher** To launch processes inside the container, use
  `qmc exec ...`, instead of the old `podman qm exec ...`.
- **Better integration** There is now a qmc-integration rpm you can
  install in the qmc rootfs, which allow features like synchronizing
  network status with the host. Additionally the systemd output
  (e.g. during boot) in the qmc container is visible in the host
  journal (in the qmc.service output).

For the legacy Podman-based version and its documentation, see the
[`qm-1.3.z` branch](https://github.com/containers/qm/tree/qm-1.3.z).

## qmc SELinux policy

The qmc SELinux policy isolates QM parts of the operating system
from the other domain-specific functional safety levels, such as ASIL.

The main purpose of this policy is to prevent applications and container
tools from interfering with other processes on the system. The qmc must
isolate containers from `qmc_t` processes as well as from other containers.

For now, all of the control processes in the qmc other than containers run
with the same `qmc_t` type. For more information, refer to `man qmc_selinux`.

For support with a specific SELinux issue, open a [qmc issue](https://github.com/containers/qm/issues)
and include the SELinux error output from a recent qmc-related operation.

The following commands yield output that can help determine the root cause of the issue:

```console
ausearch -m avc -ts recent | audit2why
journalctl -t setroubleshoot
sealert -a /var/log/audit/audit.log
```

## BlueChi

- [BlueChi](https://github.com/containers/qm/pull/57)

The package configures the bluechi-agent within the qmc.

BlueChi is a systemd service controller intended for use in highly regulated
ecosystems that feature multi-node environments with a predefined number of nodes.
Potential use cases can be found in industries that require functional safety,
such as the transportation industry in which services must be controlled across different
edge devices and where traditional orchestration tools do not comply with
regulatory requirements.

Systems with qmc installed have two systemd processes running on them. The qmc
bluechi-agent is based on the hosts `/etc/bluechi/agent.conf` file. By default, any
changes to the system's `agent.conf` file are reflected in the qmc `/etc/bluechi/agent.conf` file.
You can further customize the qmc bluechi-agent by adding content to the
`/usr/lib/qmc/rootfs/etc/bluechi/agent.conf.d/` directory.

```console
# dnf install -y python3-dnf-plugins-core
# dnf config-manager --set-enabled crb
```

## RPM building dependencies

To build qmc packages on CentOS Stream 10, enable the Code Ready Builder
repository for access to the `golang-github-cpuguy83-md2man` package.

## How OOM score adjustment is used in qmc

The Linux host kernel controls ASIL and QM processes. The Out-of-Memory (OOM) Killer is part of the Linux
kernel's memory management subsystem. OOM Killer terminates processes to release RAM in memory-constrained conditions.
The `oom_score_adj` parameter refers to the Out-of-Memory score adjustment in Linux operating systems.
The OOM Killer uses the `oom_score_adj` parameter to decide which processes to terminate when the system is
critically low on memory.

By fine-tuning which processes are more likely to be terminated during low-memory situations,
critical processes can be protected, which enhances the overall stability of the system.

- For example, ASIL applications are essential to maintaining functional safety in automotive systems.
You can set their OOM score adjustment value from *-1* to *-1000*. To prioritize their operation
even in low-memory situations, setting the value to *-1000* makes the process immune to the OOM killer
and ensures that ASIL applications are the last to be terminated.

- The qmc process has a default OOM score adjustment value set to *500*, configured via the `qmc.service` file.

```console
systemctl show qmc.service -p OOMScoreAdjust
OOMScoreAdjust=500
```

- All nested containers created inside the qmc have a default OOM score adjustment of *750*.

```console
$ cat /usr/share/qmc/containers.conf | grep oom_score_adj
oom_score_adj = 750
```

### Adjusting OOM Score for Nested Containers

You can customize the OOM score adjustment for nested containers running inside qmc. This requires both nested
container configurations and qmc capability adjustments.

**Important Note:** To customize OOM scores for qmc nested containers, you need to add the `SYS_RESOURCE` capability.
The default qmc configuration drops `SYS_RESOURCE` capability for security reasons. While adding this capability is not
recommended, if it's absolutely necessary, the steps below demonstrate how to modify the default qmc container
definition.

#### Step 1: Create Nested Container Configurations

Create nested container configurations in `/etc/qmc/containers/systemd/`:

**Create:** `/etc/qmc/containers/systemd/nested.container`

```ini
[Container]
ContainerName=nested
Image=alpine:latest
Exec=sleep 1d
Network=none

[Service]
OOMScoreAdjust=1000
```

**Create:** `/etc/qmc/containers/systemd/nested2.container`

```ini
[Container]
ContainerName=nested2
Image=alpine:latest
Exec=sleep 1d
Network=none

[Service]
OOMScoreAdjust=100
```

#### Step 2: Modify qmc Capabilities (Required but Not Recommended)

Create a qmc drop-in file to override the default capability restrictions. This adds back the `SYS_RESOURCE` capability
that qmc drops by default:

**Create:** `/etc/qmc.conf.d/100-capabilities.conf`

```json
{"capabilities": [{"name": "CAP_SYS_RESOURCE"}]}
```

#### Step 3: Verify and Apply the Configuration

1. **Check the merged container configuration:**

   ```bash
   qmc inspect --field capabilities
   ```

2. **Apply the changes:**

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl restart qmc
   ```

3. **Test the nested containers inside qmc:**

   ```bash
   # Enter the qmc container
   sudo qmc exec -t /bin/bash

   # Start first nested container and check its OOM score
   systemctl start nested
   PID=$(podman inspect -f '{{.State.Pid}}' nested)
   cat /proc/$PID/oom_score_adj
   # Should output: 1000

   # Start second nested container and check its OOM score
   systemctl start nested2
   PID=$(podman inspect -f '{{.State.Pid}}' nested2)
   cat /proc/$PID/oom_score_adj
   # Should output: 100
   ```

This allows fine-grained control over OOM killer priority for different nested containers based on their importance.

### Priority process of OOM killer in the qmc context

```txt
+-------------------------------------------------------------+
| The Priority Process of OOM Killer in the qmc Context       |
+-------------------------------------------------------------+

------------------------------------ Kernel space -----------------------------------------------

                           +--------------------------------+
                           | Out of Memory Killer Mechanism |
                           |          (OOM Killer)          |
                           +--------------------------------+
                                          |
                                          v
                           +--------------------------------+
                           |       Kernel Scheduler         |
                           +--------------------------------+

------------------------------------ User space -------------------------------------------------

                    +----------------------------------------+
                    |       Out of Memory Score Adjustment   |
                    |            (oom_score_adj)             |
                    +----------------------------------------+
                                    |
                                    |
                                    v (Processes Priority side by side)
      +-----------------------------+--------------------------+-----------------------+
      |                             |                          |                       |
      v                             v                          v                       v
+------------------+  +----------------------------+   +-----------------+     +-----------------+
|                  |  |                            |   |                 |     |                 |
|   qmc Container  |  |  Nested Containers by qmc  |   |  ASIL Apps      |     | Other Processes |
|                  |  |                            |   |                 |     |                 |
|     OOM Score    |  |         OOM Score          |   |   OOM Score     |     |    OOM Score    |
|        500       |  |            750             |   |   -1 to -1000   |     |    (default: 0) |
+------------------+  +----------------------------+   +-----------------+     +-----------------+
          |                         |                           |                      |
          v                         v                           v                      v
   +----------------+      +----------------+         +--------------------+    +-----------------+
   | Lower priority |      | Higher priority|         | Very low priority  |    | Default priority|
   | for termination|      | for termination|         | for termination    |    | for termination |
   +----------------+      +----------------+         +--------------------+    +-----------------+
                                    |
                                    |
                                    |
                                    v
         +-------------------------------------------------------------+
         |                                                             |
         | In conclusion, all nested containers created inside qmc     |
         | have their OOM score adjustment set to 750, making them     |
         | more likely to be terminated first compared to the qmc      |
         | process.                                                    |
         |                                                             |
         | When compared to ASIL applications, nested containers       |
         | will have an even higher likelihood of being terminated.    |
         |                                                             |
         | Compared to other processes with the default adjustment     |
         | value of 0, nested containers are still more likely to be   |
         | terminated first, ensuring the system and ASIL apps are     |
         | kept as safe as possible.                                   |
         |                                                             |
         +-------------------------------------------------------------+

------------------------------------ User space -------------------------------------------------

------------------------------------ Kernel space -----------------------------------------------
```

## Contributing to the qmc project

For information about how to contribute to the qmc project, see the [Developers documentation README](docs/devel/README.developer.md).

## Realtime

To enable real-time removal of sched_* blockage via seccomp, use the following schema:

```bash
mkdir -p /etc/qmc.conf.d
cat > /etc/qmc.conf.d/50-realtime.conf <<'EOF'
{"seccomp": "/usr/share/containers/seccomp.json"}
EOF
systemctl restart qmc.service
```

This uses the standard containers seccomp profile in place of qmc's
profile that has additional realtime scheduling restrictions.

## Talks and videos

Let's spread the knowledge regarding qmc. If you have interesting content pertaining to
qmc-related technology, please share it with us.

## RPM mirrors

Looking for a specific version of qmc? Search the [CentOS Automotive SIG Stream Mirror](https://mirror.stream.centos.org/SIGs/10-stream/automotive/aarch64/packages-main/Packages/q/). The packages in CentOS Automotive SIG Stream Mirror are for experimentation only.

## Configuring qmc

qmc runs through the native `qmc.service`. Container settings belong in JSON files
under `/etc/qmc.conf.d/`. Systemd resource limits and service ordering belong in
`/etc/systemd/system/qmc.service.d/`. Keep vendor files unchanged.

See [configuration](docs/docs/configuration.md) for precedence and examples.

### Modifying the `MemoryHigh` variable

To override the default settings, create a new drop-in `.conf` file in the
`/etc/systemd/system/qmc.service.d/` directory. This method ensures that qmc memory
usage is controlled without modifying the base system configuration.

1. Check the current memory limit:

```bash

systemctl show -P MemoryHigh qmc

infinity

```

The command output `infinity` indicates that `MemoryHigh` is unlimited. You can
see this setting in `/usr/lib/systemd/system/qmc.service`.

1. Create a directory for the new drop-in file:

```bash

mkdir -p /etc/systemd/system/qmc.service.d/

```

1. Create a new drop-in file:

```bash
vim /etc/systemd/system/qmc.service.d/100-MemoryHigh.conf
```

In this example, the new drop-in file is named `100-MemoryHigh.conf`. You can choose a different name,
but be aware that the configuration is built in alphabetical order of the drop-in files.

1. Edit the file to add the following content:

```bash

[Service]

MemoryHigh=2G

```

`MemoryHigh` is specified in gigabytes. 2G means 2 gigabytes.

1. Preview the updated systemd configuration:

```bash

systemctl cat qmc.service

```

1. Reload systemd and restart `qmc.service` to apply the configuration changes:

```bash

systemctl daemon-reload

systemctl restart qmc.service

```

1. Verify the value of `MemoryHigh`:

```bash

systemctl show -P MemoryHigh qmc

2147483648
```

Memory values are displayed in bytes; 2147483648 bytes = 2G, which confirms that `MemoryHigh` is set to 2G.
