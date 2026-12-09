#!/bin/bash -x

# shellcheck disable=SC1091
source ../e2e/lib/utils

# Verify podman run and exec container inside qm with service file
check_qm_podman_quadlet_is_ok(){
    info_message "check_qm_podman_quadlet_is_ok(): \
    prepare quadlet files for qmc-sanity-test.container"
    cat > "/etc/qmc/containers/systemd/qmc-sanity-test.container" <<EOF
[Unit]
Description=the qmc-sanity-test sleep container
After=local-fs.target

[Container]
Image=quay.io/fedora/fedora
Exec=sleep 1000

[Install]
# Start by default on boot
WantedBy=multi-user.target default.target
EOF
    info_message "check_qm_podman_quadlet_is_ok(): qmc-sanity-test container reload & restart"
    exec_cmd "qmc exec systemctl daemon-reload"
    if ! exec_cmd "qmc exec systemctl start qmc-sanity-test" --return; then
        qmc exec systemctl status --no-pager --full qmc-sanity-test || true
        qmc exec journalctl --boot --no-pager --unit qmc-sanity-test --lines 100 || true
        exit 1
    fi
    exec_cmd "qmc exec systemctl status qmc-sanity-test | grep -i started"
    exec_cmd "qmc exec podman run fedora echo Hello QM"
    info_message "PASS: check_qm_podman_quadlet_is_ok()"
    exit 0
}

check_qm_podman_quadlet_is_ok
