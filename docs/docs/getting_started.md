## Installing qmc

The first step to getting started with qmc is installation.

Fedora or CentOS Stream 10:
On Fedora and CentOS-Stream systems (with EPEL repository enabled), qmc can be directly installed via:

```bash
dnf install qmc
```

### RPM Mirrors

Looking for a specific version of qmc?
Search in the mirrors list below.

[CentOS Automotive SIG - qmc package](https://mirror.stream.centos.org/SIGs/10-stream/automotive/aarch64/packages-main/Packages/q/)

## Preparing and starting qmc

Automotive images normally prepare the qmc rootfs during the image build.
For a regular writable installation, use:

```sh
sudo /usr/share/qmc/setup
sudo systemctl status qmc.service
sudo qmc exec -t /bin/bash
```

Use `setup --help` for custom rootfs, writable etc and writable var paths.
On immutable systems, add software to the rootfs during image construction.
The launcher keeps the rootfs read-only and provides writable etc and var trees.

## User namespaces

The default `auto` mode enables user namespaces when both host subordinate-ID
files contain ranges for `qmc_root`; otherwise qmc runs without them.
The helper creates the accounts, ranges and a `userns: required` drop-in:

```sh
sudo /usr/share/qmc/userns enable
```

Before restarting qmc, prepare the rootfs and writable etc/var trees with on-disk
ownership matching those ranges, for example with automotive-image-builder.
The helper does not shift filesystem ownership. Use `--qmc-root-dir` when the
prepared rootfs has a custom location. To disable:

```sh
sudo /usr/share/qmc/userns disable
```

Disabling writes `userns: off` explicitly; restore matching filesystem ownership
before restarting. Only the generated runtime mounts require ID mapping support;
see [configuration](configuration.md#user-namespaces).
With user namespaces enabled, host process listings show users such as
`qmc_root` and `qmc_dbus`.
