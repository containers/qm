#!/bin/bash -evx

# shellcheck disable=SC1091

. ../common/prepare.sh

check_var_partition(){
   name_of_qm_var_partition="part /var/qmc"

   # In the ostree image
   if stat /run/ostree-booted > /dev/null 2>&1; then
      name_of_qm_var_partition="part /var"
   else
      # In the centos cloud image
      local release_id
      release_id=$(grep -oP '(?<=^ID=)\w+' <<< "$(tr -d '"' < /etc/os-release)")
      if [[ "$release_id" == "centos" ]]; then
         name_of_qm_var_partition="part /usr/lib/qmc/rootfs/var"
      fi
   fi

   # Prints all available block devices to make it easier to debug
   exec_cmd "lsblk"
   exec_cmd "df -kh"
   # If there is no separate /var partition this test will terminate early
   if [[ "$(lsblk -o 'MAJ:MIN,TYPE,MOUNTPOINTS')" =~ ${name_of_qm_var_partition} ]]; then
      info_message "A separate /var partition was detected on the image."
   else
      info_message "FAIL: No separate /var partition was detected on the image."
      info_message "Test terminated, it requires a separate /var disk partition for QM to run this test."
      exit 1
   fi
}


check_var_partition
trap disk_cleanup EXIT
prepare_test

cat > "${DROP_IN_DIR}/90-ffi-memory.conf" <<'EOF'
{"memory-max": "5G"}
EOF

reload_config

running_container_in_qm
LOCK_DISK_SPACE=${LOCK_DISK_SPACE:-2G}
exec_cmd "qmc exec /bin/bash -c \
         'podman exec -it ffi-qm ./QM/file-allocate'"

if ! eval "fallocate -l ${LOCK_DISK_SPACE} /root/file.lock" ; then
   info_message "FAIL: No space left on device."
   qmc exec /bin/bash -c 'podman  rmi -i -f --all; echo $?'
   exit 1
fi

ls -lh /root/file.lock
info_message "PASS: The disk in qm is full, host is not affected."

# Calling cleanup QM directory to workaround exit code once
# /var/qmc disk is full.
qmc exec /bin/bash -c 'podman  rmi -i -f --all; echo $?'
