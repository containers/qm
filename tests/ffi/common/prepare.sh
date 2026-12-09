#!/bin/bash
# shellcheck disable=SC1091
. ../../e2e/lib/utils

export DROP_IN_DIR="/etc/qmc.conf.d/"
OSTREE_PATH="/run/ostree"

# Checks if the system is running under OSTree.
# This function determines if the system is using OSTree by checking for the
# existence of the directory specified by the OSTREE_PATH environment variable.
# Returns:
# 0 (success) if the OSTREE_PATH directory exists, indicating the system is
# running under OSTree.
# 1 (failure) if the OSTREE_PATH directory does not exist, indicating the
# system is not running under OSTree.
is_ostree() {
   if [ -d "${OSTREE_PATH}" ]; then
      echo "The system is running under OSTree."
      return 0
   else
      echo "The system is not running under OSTree."
      return 1
   fi
}

prepare_test() {
   # Test-owned qmc drop-ins use the 90-ffi- prefix.
   exec_cmd "mkdir -p ${DROP_IN_DIR}"
}

disk_cleanup() {
   # Clean large size files created by tests inside qm part
   remove_file=$(find /var/qmc -size +2G)
   if [ -n "${remove_file}" ]; then
      exec_cmd "rm -rf ${remove_file}"
   fi
   # Remove all containers in qm (don't care about stop in clean-up)
   if systemctl is-active --quiet qmc.service; then
      exec_cmd "qmc exec /usr/bin/podman rm -af"
   else
      info_message "SKIP: qm is not running, nested 'podman rm -af' not executed."
   fi
   if test -d "${DROP_IN_DIR}"; then
      rm -f "${DROP_IN_DIR}"/90-ffi-*.conf
   fi
   exec_cmd "systemctl daemon-reload"
   exec_cmd "systemctl restart qmc"
   # Clean large size files created by tests inside host part
   remove_file=$(find /root -size +1G)
   if [ -n "${remove_file}" ]; then
      exec_cmd "rm -f ${remove_file}"
   fi
}

# Remove all containers in host, then disk_cleanup.
# e.g. trap 'cleanup_host_then_qm ffi-asil' EXIT
cleanup_host_then_qm() {
   local container_name
   for container_name in "$@"; do
      [ -n "${container_name}" ] || continue
      podman rm -f "${container_name}" >/dev/null 2>&1 || true
   done
   disk_cleanup
}

reload_config() {
   exec_cmd "systemctl daemon-reload"
   exec_cmd "systemctl restart qmc"
   # Add verification loop for qm status
   if timeout 30 bash -c "until systemctl is-active qmc; do sleep 1; done"; then
      info_message "PASS: Service QM is Active."
   else
      info_message "FAIL: Service QM is not Active"
      exit 1
   fi
}

running_container_in_qm() {
   if ! timeout 60 bash -c 'until qmc exec /usr/bin/systemctl is-active ffi-qm -q; do sleep 1; done'; then
      info_message "FAIL: ffi-qm did not start within 60s"
      return 1
   fi
   info_message "qm was started: $(systemctl status qmc | grep Active | cut -d ';' -f 2)"
}

# systemd can report ffi-qm Active before nested podman reliably accepts exec.
ffi_qm_nested_ready() {
   local wait_sec="${1:-60}"
   if timeout "${wait_sec}" bash -c "until qmc exec /usr/bin/podman exec ffi-qm true 2>/dev/null; do sleep 1; done"; then
      info_message "ffi-qm nested podman exec is ready"
   else
      info_message "FAIL: ffi-qm nested exec not ready within ${wait_sec}s"
      exit 1
  fi
}
