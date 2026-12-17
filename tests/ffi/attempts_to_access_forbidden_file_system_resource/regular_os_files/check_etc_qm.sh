#!/bin/bash -euvx

# shellcheck disable=SC1091
. ../../../e2e/lib/utils

check_etc_qm_not_accessible(){
    # Check /etc/qmc is not accessible in the QM partition
    if qmc exec test -d /etc/qmc; then
        info_message "Found /etc/qmc in the QM partition: $(qmc exec ls -l /etc/qmc)"
        info_message "FAIL: check_etc_qm_not_accessible: Check for /etc/qmc in the QM partition failed, it should not be accessible."
        exit 1
    else
        info_message "PASS: check_etc_qm_not_accessible: As expected, /etc/qmc is not accessible in the QM partition."
        exit 0
    fi
}

check_etc_qm_not_accessible