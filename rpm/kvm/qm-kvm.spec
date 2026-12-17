%global debug_package %{nil}

# rootfs_qm, Define rootfs macro for QM environment not need, do to install command from host
# dnf install --setopt=reposdir=/etc/yum.repos.d  <package>
# using qm_sysconfdir /etc/qmc/ overlay preventing the detection of quadletfile, need to install
# in the overlay of etc under the host
%define qm_sysconfdir %{_sysconfdir}/qmc

Name: qm-kvm
# Version: 0
Version: %{version}
Release: 1%{?dist}
Summary: Drop-in configuration for QM containers to mount bind /dev/kvm
License: GPL-2.0-only
URL: https://github.com/containers/qm
Source0: %{url}/archive/qm-kvm-%{version}.tar.gz
BuildArch: noarch

Requires: qmc >= %{version}

%description -n qm-kvm
This subpackage provides a drop-in configuration for the QM environment to enable mount binding of `/dev/kvm` from the host system to containers. This configuration is essential for supporting KVM-based virtualization within QM containers.

%prep
%autosetup -Sgit -n qm-kvm-%{version}

%build

%install
# Create the directory for drop-in configurations
install -d %{buildroot}%{_datadir}/qmc/qmc.conf.d
install -d %{buildroot}%{qm_sysconfdir}/containers/systemd

# Install the KVM drop-in configuration file
install -m 644 %{_builddir}/qm-kvm-%{version}/data/qmc.conf.d/60-qmc-kvm.conf \
    %{buildroot}%{_datadir}/qmc/qmc.conf.d/60-qmc-kvm.conf
install -m 644 %{_builddir}/qm-kvm-%{version}/subsystems/kvm/etc/containers/systemd/kvm.container \
    %{buildroot}%{qm_sysconfdir}/containers/systemd/kvm.container

%files -n qm-kvm
%license LICENSE
%doc README.md SECURITY.md
%{_datadir}/qmc/qmc.conf.d/60-qmc-kvm.conf
%{qm_sysconfdir}/containers/systemd/kvm.container

%changelog
* Fri Jul 21 2023 RH Container Bot <rhcontainerbot@fedoraproject.org>
- Initial standalone spec for the QM KVM subpackage.
