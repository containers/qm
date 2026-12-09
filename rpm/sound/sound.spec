%global debug_package %{nil}

# Define the rootfs macros
%define qm_sysconfdir %{_sysconfdir}/qmc

Name: qm-sound
Version: %{version}
Release: 1%{?dist}
Summary: Drop-in configuration for QM containers to mount bind /dev/snd
License: GPL-2.0-only
URL: https://github.com/containers/qm
Source0: %{url}/archive/qm-sound-%{version}.tar.gz
BuildArch: noarch

Requires: qmc >= %{version}

%description
This subpackage installs a drop-in configuration for QM containers,
enabling the mount bind of the audio device `/dev/snd` from the host to
the container and nested containers.

%prep
%autosetup -Sgit -n qm-sound-%{version}

%build
# No build necessary for this configuration package

%install
# Install drop-in configuration for /dev/snd
# Create the directory for drop-in configurations
install -d %{buildroot}%{_datadir}/qmc/qmc.conf.d
install -d %{buildroot}%{qm_sysconfdir}/containers/systemd

install -m 644 %{_builddir}/qm-sound-%{version}/subsystems/sound/etc/containers/systemd/audio.container \
    %{buildroot}%{qm_sysconfdir}/containers/systemd/audio.container
# Install the sound drop-in configuration file
install -m 644 %{_builddir}/qm-sound-%{version}/data/qmc.conf.d/60-qmc-sound.conf \
    %{buildroot}%{_datadir}/qmc/qmc.conf.d/60-qmc-sound.conf

%files
%license LICENSE
%doc README.md SECURITY.md
%{_datadir}/qmc/qmc.conf.d/60-qmc-sound.conf
%{qm_sysconfdir}/containers/systemd/audio.container

%changelog
* Fri Jul 21 2023 RH Container Bot <rhcontainerbot@fedoraproject.org>
- Initial release focused on enabling mount bind for /dev/snd in QM environments.
