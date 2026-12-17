#!/bin/bash -euvx

# shellcheck disable=SC1091
. ../../../e2e/lib/utils

check_usr_share_qm_not_accessible(){
    # Check /usr/share/qmc is not accessible in the QM partition
    if qmc exec test -d /usr/share/qmc; then
        info_message "Found /usr/share/qmc in the QM partition: $(qmc exec ls -l /usr/share/qmc)"
        info_message "FAIL: check_usr_share_qm_not_accessible: Check for /usr/share/qmc in the QM partition failed, it should not be accessible."
        exit 1
    else
        info_message "PASS: check_usr_share_qm_not_accessible: As expected, /usr/share/qmc is not accessible in the QM partition."
        exit 0
    fi
}

check_usr_share_qm_not_accessible