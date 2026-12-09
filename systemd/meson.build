# SPDX-License-Identifier: GPL-2.0-only
foreach unit : ['qmc.service', 'qmc-resolv-conf.path', 'qmc-resolv-conf.service',
                'qmc-signal@.service', 'qmc-network-integration.service']
  configure_file(input: unit + '.in', output: unit,
    configuration: service_config, install_dir: unit_dir)
endforeach
install_data('00-qmc-forwarding.conf', '90-qmc-launch.conf', install_dir: sysctl_dir)
