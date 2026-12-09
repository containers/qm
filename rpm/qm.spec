# Some bits borrowed from the openstack-selinux and container-selinux packages
%global moduletype services
%global modulenames qmc
%global seccomp_json %{_datadir}/qmc/seccomp-no-rt.json
%global setup_tool %{_datadir}/qmc/setup

%global _installscriptdir %{_prefix}/lib/qmc

# Keep the debug packages with qmc while the source package remains qm.
# RPM's automatic split looks up debugsource by the source package name and
# otherwise recommends qm-debuginfo, which is empty and not emitted here.
# Define both packages explicitly to recommend qmc-debugsource instead.
%global _debuginfo_subpackages 0
%define _debuginfo_template %{expand:
%package -n qmc-debuginfo
Summary: Debug information for qmc
AutoReq: 0
AutoProv: 1
%{?_debugsource_packages:Recommends: qmc-debugsource%{?_isa} = %{?epoch:%{epoch}:}%{version}-%{release}}
%description -n qmc-debuginfo
Debug information for the qmc executable.
%files -n qmc-debuginfo -f debugfiles.list
}
%define _debugsource_template %{expand:
%package -n qmc-debugsource
Summary: Debug sources for qmc
Provides: qm-debugsource = %{?epoch:%{epoch}:}%{version}-%{release}
Provides: qm-debugsource%{?_isa} = %{?epoch:%{epoch}:}%{version}-%{release}
AutoReqProv: 0
%description -n qmc-debugsource
Source files for debugging the qmc executable.
%files -n qmc-debugsource -f debugsourcefiles.list
}

# Usage: _format var format
# Expand 'modulenames' into various formats as needed
# Format must contain '$x' somewhere to do anything useful
%global _format() export %1=""; for x in %{modulenames}; do %1+=%2; %%1+=" "; done;

# copr_username is only set on copr environments, not on others like koji
%if "%{?copr_username}" != "centos-automotive-sig" && "%{?copr_projectname}" != "qm-next"
%bcond_with copr
%else
%bcond_without copr
%endif

Name: qm
# Set different Epochs for copr and koji
%if %{with copr}
Epoch: 101
%endif
# Keep Version in upstream specfile at 0. It will be automatically set
# to the correct value by Packit for copr and koji builds.
# IGNORE this comment if you're looking at it in dist-git.
Version: 0
%if %{defined autorelease}
Release: %autorelease
%else
Release: 1
%endif
License: GPL-2.0-only
URL: https://github.com/containers/qm
Summary: Containerized environment for running Quality Management software
Source0: %{url}/archive/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires: golang-github-cpuguy83-md2man
BuildRequires: container-selinux
BuildRequires: make
BuildRequires: gcc
BuildRequires: pkgconfig(json-c)
BuildRequires: pkgconfig(libmnl)
BuildRequires: pkgconfig(libnftables)
BuildRequires: pkgconfig(libsystemd) >= 254
BuildRequires: meson
BuildRequires: ninja-build
BuildRequires: git-core
BuildRequires: pkgconfig(systemd)
BuildRequires: selinux-policy >= %_selinux_policy_version
BuildRequires: selinux-policy-devel >= %_selinux_policy_version
BuildRequires: bluechi-selinux
BuildRequires: python3
BuildRequires: systemd-rpm-macros
BuildRequires: jq

%description
Source package for the QM container environment and its integration services.

%package -n qmc
Summary: Containerized environment for running Quality Management software
Provides: qm = %{?epoch:%{epoch}:}%{version}-%{release}
Obsoletes: qm < %{?epoch:%{epoch}:}%{version}-%{release}

Recommends: selinux-policy-targeted >= %_selinux_policy_version

Requires: containers-common
Requires: selinux-policy >= %_selinux_policy_version
Requires(post): selinux-policy-base >= %_selinux_policy_version
Requires(post): selinux-policy-any >= %_selinux_policy_version
Requires(post): policycoreutils
Requires(post): libselinux-utils
Requires: jq
Requires: crun
Requires: systemd >= 254
Requires: /usr/bin/true
Requires: shadow-utils
%{?systemd_requires}
# Retired tools and OCI device hooks; no command compatibility implied.
Obsoletes: qmctl < %{?epoch:%{epoch}:}2
Obsoletes: qm-ctl < %{?epoch:%{epoch}:}2
Obsoletes: qm-launch < 1
Obsoletes: qm-oci-hooks < 0.2

%description -n qmc
This package allow users to setup an environment which prevents applications
and container tools from interfering with other all other processes on the
system.

The QM runs its own version of systemd and Podman to isolate not only the
applications and containers launched by systemd and Podman but systemd and
Podman themselves.

Software install into the QM environment under `/usr/lib/qmc/rootfs` is
automatically isolated from the host. If developers need to further
isolate there applications from other processes in the QM they should
use container tools like Podman.

%package -n qmc-integration
Summary: Integration of QM with host services
Provides: qm-integration = %{?epoch:%{epoch}:}%{version}-%{release}
BuildArch: noarch
Requires: systemd
Requires: /usr/bin/sleep
%{?systemd_requires}

%description -n qmc-integration
Optional systemd services running inside QM. Install this package
inside the QM rootfs to support e.g. wait for host network readiness.

%prep
%autosetup -Sgit -n %{name}-%{version}

%build
%meson
%meson_build

%install
%meson_install

%check
%meson_test

%pre -n qmc
# Stop the old generated unit before its Quadlet disappears. Store activation
# outside /run/qmc, whose contents belong to runtime cleanup.
if [ -d /run/systemd/system ]; then
    if [ -f /etc/systemd/system/qmc.service ]; then
        echo 'QM: move the full /etc/systemd/system/qmc.service override aside and migrate its settings to qmc.service.d before upgrading.' >&2
        exit 1
    fi
    umask 077
    mkdir -p /run/qmc-rpm-upgrade
    : > /run/qmc-rpm-upgrade/state
    for unit in qm.service qmc.service; do
        if systemctl is-active --quiet "$unit"; then
            echo active >> /run/qmc-rpm-upgrade/state
            systemctl stop "$unit" || exit 1
        fi
        case "$(systemctl is-enabled "$unit" 2>/dev/null)" in
            enabled|enabled-runtime|generated) echo enabled >> /run/qmc-rpm-upgrade/state ;;
        esac
    done
    # The old Quadlet normally removes its container on stop. Only remove a
    # stopped leftover explicitly labelled as belonging to that unit.
    if command -v podman >/dev/null &&
       [ "$(podman inspect --format '{{ index .Config.Labels "PODMAN_SYSTEMD_UNIT" }}' qm 2>/dev/null)" = qm.service ]; then
        podman rm qm || exit 1
    fi
fi

%post -n qmc
%_format MODULES %{_datadir}/selinux/packages/$x.pp.bz2
. %{_sysconfdir}/selinux/config
%selinux_modules_install -s ${SELINUXTYPE} $MODULES
# Execute the script to create seccomp rules after the package is installed
/usr/share/qmc/create-seccomp-rules
# The binary was unpacked before its new file-context rule was installed.
/sbin/restorecon %{_bindir}/qmc
%systemd_post qmc.service qmc-network-integration.service
%sysctl_apply 00-qmc-forwarding.conf 90-qmc-launch.conf

%preun -n qmc
%systemd_preun qmc.service qmc-resolv-conf.path qmc-resolv-conf.service qmc-network-integration.service qmc-signal@.service
# Preserve the prepared rootfs and application data on package removal. An
# explicit setup --remove-qmc-rootfs remains available before uninstalling.

%postun -n qmc
%systemd_postun qmc.service qmc-resolv-conf.path qmc-resolv-conf.service qmc-network-integration.service qmc-signal@.service
if [ $1 -eq 0 ]; then
   # This section executes only on package removal, not on upgrade
   . %{_sysconfdir}/selinux/config
   %selinux_modules_uninstall -s ${SELINUXTYPE} %{modulenames}
   if [ -f %{seccomp_json} ]; then
     /bin/rm -f %{seccomp_json}
   fi
fi

%posttrans -n qmc
if [ -d /run/systemd/system ]; then
    systemctl daemon-reload
    if [ -f /run/qmc-rpm-upgrade/state ]; then
        if grep -q '^enabled$' /run/qmc-rpm-upgrade/state; then
            systemctl enable qmc.service
        fi
        if grep -q '^active$' /run/qmc-rpm-upgrade/state; then
            systemctl start qmc.service || echo 'QM: startup failed; see journalctl -u qmc.service and the configuration migration guide.' >&2
        fi
        rm -f /run/qmc-rpm-upgrade/state
        rmdir /run/qmc-rpm-upgrade
    fi
fi

%post -n qmc-integration
%systemd_post qmc-wait-for-host-network.service

%preun -n qmc-integration
%systemd_preun qmc-wait-for-host-network.service qmc-signal@.path qmc-signal@.target

%postun -n qmc-integration
%systemd_postun qmc-wait-for-host-network.service qmc-signal@.path qmc-signal@.target

#define license tag if not already defined
%{!?_licensedir:%global license %doc}

%files -n qmc
%license LICENSE
%doc CODE-OF-CONDUCT.md NOTICE README.md SECURITY.md
%dir %{_datadir}/selinux
%{_datadir}/selinux/*
%dir %{_datadir}/qmc
%{_bindir}/qmc
%{_datadir}/qmc/qmc.json
%{_datadir}/qmc/qmc.conf
%dir %{_datadir}/qmc/qmc.conf.d
%dir %{_sysconfdir}/qmc.conf.d
%{_datadir}/qmc/containers.conf
%{_datadir}/qmc/contexts
%{_datadir}/qmc/file_contexts
%{_datadir}/qmc/setup
%{_datadir}/qmc/userns
%{_datadir}/qmc/create-seccomp-rules
%{_datadir}/qmc/qmc-rootfs
%{_datadir}/qmc/qmc-storage-settings
%{_datadir}/qmc/check-config-migration
%{_unitdir}/qmc.service
%{_unitdir}/qmc-resolv-conf.path
%{_unitdir}/qmc-resolv-conf.service
%{_unitdir}/qmc-signal@.service
%{_unitdir}/qmc-network-integration.service
%{_sysctldir}/00-qmc-forwarding.conf
%{_sysctldir}/90-qmc-launch.conf
%{_mandir}/man8/*
%{_mandir}/man1/qmc.*
%{_mandir}/man5/qmc.conf.*
%ghost %dir %{_installscriptdir}
%ghost %dir %{_installscriptdir}/rootfs
%ghost %{_installscriptdir}/rootfs/*

%files -n qmc-integration
%license LICENSE
%{_unitdir}/qmc-wait-for-host-network.service
%{_unitdir}/qmc-signal@.path
%{_unitdir}/qmc-signal@.target

%changelog
%if %{defined autochangelog}
%autochangelog
%else
* Fri Jul 21 2023 RH Container Bot <rhcontainerbot@fedoraproject.org>
- Placeholder changelog for envs that are not autochangelog-ready
%endif
