% qmc 8

## NAME

qmc - Set up a Containerized environment for running Functional Safety QM (Quality Management) software.

## SYNOPSIS

This package allows users to set up an environment that prevents applications
and container tools from interfering with other processes on the
system.

The qmc runs its own version of systemd and Podman to isolate not only the
applications and containers launched by systemd and Podman but also systemd and
Podman themselves. In other words, the systemd and Podman launched within the qmc environment cannot affect the systemd
or Podman processes running outside of that environment.

Software installed into the qmc environment under the /usr/lib/qmc/rootfs
directory is automatically isolated from the host. If developers need to
further isolate their applications from other processes in the qmc, they should
use container tools like Podman.

## INSTALL

After the qmc software package is installed, execute the
/usr/share/qmc/setup script to setup and install the /usr/lib/qmc/rootfs
with packages to run an isolated environment. The setup script installs the
**selinux-policy-targeted**, **podman**, **systemd**, and **bluechi** packages.
Setup enables and starts the native `qmc.service`, using qmc and crun. On image
builds, `--skip-systemctl` prepares files and enablement without contacting a
running service manager. Existing image build pipelines can supply the rootfs.

```sh
/usr/share/qmc/setup
systemctl status qmc.service
journalctl -b -u qmc.service
```

## CGroups and container configuration

Use JSON `/etc/qmc.conf.d/*.conf` files for container settings and systemd
`/etc/systemd/system/qmc.service.d/*.conf` files for service limits and ordering.
See qmc.conf(5). Inspect configuration with `qmc inspect`, then restart qmc.
Systemd drop-ins also require `systemctl daemon-reload`.

The default rootfs is `/usr/lib/qmc/rootfs`, with writable `/etc/qmc` and `/var/qmc`.
Setup accepts `--rootfs`, `--rwetcfs` and `--rwvarfs` to prepare custom locations.
Package removal preserves these filesystems. To explicitly remove them before
uninstalling, run `/usr/share/qmc/setup --remove-qmc-rootfs`.

## Install Additional packages in qmc

If other packages need to be added into the qmc environment, use the `dnf` command
on the host. For example, the following example installs the dnf command into the qmc environment:

```console
# dnf install --installroot=/usr/lib/qmc/rootfs dnf
Unable to read consumer identity

Last metadata expiration check: 0:33:12 ago on Tue 11 Apr 2023 03:42:09 PM EDT.
Dependencies resolved.
================================================================================================================
 Package                                Architecture       Version                     Repository          Size
================================================================================================================
Installing:
 dnf                                    noarch             4.14.0-2.fc38               fedora             478 k
...
```

## Entering the qmc

Use qmc(1) to run a command or enter a shell inside qmc.

```console
sh-5.2# qmc exec -t sh
sh-5.2#
```

The SELinux label can be checked by executing the following:

```console
sh-5.2# id -Z
system_u:system_r:qmc_t:s0
```

Notice that the process is running as `qmc_t`, indicating that the process is a
confined qmc process within the qmc environment.

Containers can now be run within the qmc environment using Podman.

```console
sh-5.2# podman run --rm ubi9-minimal echo hi
Resolved "ubi9-minimal" as an alias (/etc/containers/registries.conf.d/000-shortnames.conf)
Trying to pull registry.access.redhat.com/ubi9-minimal:latest...
Getting image source signatures
Checking if image destination supports signatures
Copying blob 7bffb309b4e8 done
Copying config 96179718b4 done
Writing manifest to image destination
Storing signatures
hi
```

It is recommended that Podman quadlets are used to run additional containerized
applications within the qmc. All applications within the qmc environment are
prevented from interfering with applications running outside of the qmc
environment.

## Configuring bluechi agent in the qmc

Setup derives qmc's BlueChi agent configuration from the host configuration,
with the node name prefixed by `qm.`. Customize the agent inside qmc through
`/etc/qmc/bluechi/agent.conf.d/` on the host (or the configured writable etc tree).

## Using systemd drop-in with qmc

The systemd drop-in feature allows users to extend or modify the configuration of systemd units without directly editing the unit files provided by the system package.

In this example, we will add the AllowedCPU to set as 1 for the native qmc.service:

### Create allowedcpus.conf

```console
cat  /etc/systemd/system/qmc.service.d/allowedcpus.conf

# Contents of qmc.service.d/allowedcpus.conf
[Service]
AllowedCPUs=1
```

## Tools

### qmc-rootfs

Prints the qm rootfs location previously configured during setup.

### qmc-storage-settings

Setup the initial qmc configuration for storage using the follow config files and changes:

- `${ROOTFS}/etc/containers/storage.conf`
  - uncomment `additionalimagestores`
  - add `/var/lib/shared` into `additionalimagestores`
  - uncomment and set to `true` the option `transient_store`
- `${ROOTFS}/etc/containers/container.conf`
  - add `[engine]` and `TMPDIR`

## SEE ALSO

qmc(1), qmc.conf(5),

**[podman(1)](https://github.com/containers/podman/blob/main/docs/source/markdown/podman.1.md)**,**[quadlet(5)](https://github.com/containers/podman/blob/main/docs/source/markdown/podman-systemd.unit.5.md)**, systemctl(1), systemd(1), dnf(8), [bluechi-agent(1)](https://github.com/containers/bluechi/blob/main/doc/man/bluechi-agent.1.md),[bluechi-agent.conf.5](https://github.com/containers/bluechi/blob/main/doc/man/bluechi-agent.conf.5.md)
