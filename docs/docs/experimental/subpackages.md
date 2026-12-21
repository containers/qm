# Subpackages

Subpackages are **experimental approach** to deliver in a single point (RPM) dropin files
and additional requirements.

The qmc project is designed to provide a flexible and modular environment for managing
Quality Management (QM) software in containerized environments. One of the key features
of the qmc package is its support for sub-package(s), such as the qmc-dropin sub-packages.
These sub-packages are not enabled by default and are optional. However,  allow users
to easily extend or customize their qmc environment by adding specific configurations,
tools, or scripts to the containerized qmc ecosystem by simple installing or uninstalling
a RPM package into the system.

The key features of qmc Sub-Packages are

- **Modularity**
  - No configuration change, no typo or distribution rebuild/update.
    - Just dnf install/remove from the traditional rpm schema.
- **Customizability**
  - Users can easily add specific configurations to enhance or modify the behavior of their qmc containers.
- **Maintainability**
  - Sub-packages ensure that the base qmc package remains untouched, allowing easy updates without breaking custom
    configurations.
- **Simplicity**
  - Like qm-dropin provide a clear directory structure and templates to guide users in customizing their qmc
    environment.

!!! note
    The following sections describe the currently available qmc subpackages.

## Building qmc sub-packages

Choose one of the following sub-packages and build using make.

```bash
git clone git@github.com:containers/qm.git && cd qm

Example of subpackages: kvm, ros2, text2speech, wayland, sound, video

make TARGETS=video subpackages
ls rpmbuild/RPMS/noarch/
qm-mount-bind-video-<version>-<release>.noarch.rpm
```

## Installing qmc sub-packages

```bash
$ sudo dnf install ./rpmbuild/RPMS/noarch/qm-mount-bind-video-*.noarch.rpm
<SNIP>
Complete!
```

If qmc is already running, restart or reload your qmc container environment to apply the new configurations.

```bash
sudo systemctl daemon-reload
sudo systemctl restart qmc.service
```

## Removing qmc sub-packages

```bash
sudo rpm -e qm-mount-bind-video
```

## Creating your own drop-in qmc sub-package

We recommend using the existing drop-in files as a guide and adapting them to your specific needs. However, here are
the step-by-step instructions:

1) Add a drop-in file to: `data/qmc.conf.d/60-qmc-<subpackage>.conf` (JSON, installed under `/usr/share/qmc/qmc.conf.d/`)
2) Add your package as a sub-package to: `rpm/<subpackage_directory>/<subpackage>.spec`
3) Add the makefile for the sub-package and any files required by the sub-package to: `subsystems/<subpackage_directory>`
4) Test the sub-package build by running: `make clean && make TARGETS=<subpackage> subpackages`
5) Install your sub-package using: `dnf install -y rpmbuild/RPMS/noarch/<subpackage>*.noarch.rpm`
6) Restart qmc using: `sudo systemctl restart qmc.service`
7) Additionally, test it with and without enabling the sub-package using (by default it should be disabled but there
   are cases where it will be enabled by default if qmc community decide):

Example changing the spec and triggering the build via make (feel free to automate via sed, awk etc):

```bash
# Use make file to run specific subpackage
make TARGETS=wayland subpackages
```

## qmc sub-package Video

The video sub-package exposes `/dev/video0` (or many video devices required) to the container. This feature is useful
for demonstrating how to share a camera from the host system into a container using a qmc device drop-in. To showcase
this functionality, we provide the following demo:

### Building the video sub-package, installing, and restarting qmc

```bash
make TARGETS=video subpackages
sudo dnf install ./rpmbuild/RPMS/noarch/qm-mount-bind-video-*.noarch.rpm
sudo systemctl daemon-reload
sudo systemctl restart qmc.service
```

This simulates a rear camera when the user shifts into reverse gear.

In this simulation, we created a systemd service that, every time it is started, captures a snapshot from the webcam,
simulating the action of a rear camera. (Feel free to start and restart the service multiple times!)

```bash
host> sudo qmc exec -t bash

bash-5.2# systemctl daemon-reload
bash-5.2# systemctl start rear-camera

# ls -la /var/tmp/screenshot.jpg
-rw-r--r--. 1 root root 516687 Oct 13 04:05 /var/tmp/screenshot.jpg
bash-5.2#
```

### Copy the screenshot to the host and view it

```bash
host> sudo qmc exec cat /var/tmp/screenshot.jpg > screenshot.jpg
```

Great job! Now imagine all the possibilities this opens up!

## qmc sub-package Sound

### Step 1: Install the qmc Mount Bind Sound Package

To expose sound devices in qmc, follow the steps below:
Run the following commands to install the `qm-sound` package and restart qmc (if previously in use):

```bash
# Build and install the RPM for qmc sound
git clone https://github.com/containers/qm.git && cd qm
make TARGETS=sound subpackages
sudo dnf install -y rpmbuild/RPMS/noarch/qm-sound-*.noarch.rpm

# Restart qmc container (if already running)
sudo systemctl daemon-reload
sudo systemctl restart qmc.service
```

### Step 2: Identify Sound Cards

After installing the drop-in and restarting qmc, you need to identify which sound card in the Linux system will be used
in qmc. If you're familiar with your sound card setup feel free to skip this step.

To list the sound cards available on your system (in our case, we will pick the number 1):

```bash
cat /proc/asound/cards
```

**Example Output**:

```bash
 0 [NVidia         ]: HDA-Intel - HDA NVidia
                      HDA NVidia at 0x9e000000 irq 17
 1 [sofhdadsp      ]: sof-hda-dsp - sof-hda-dsp
                      LENOVO-20Y5000QUS-ThinkPadX1ExtremeGen4i
 2 [USB            ]: USB-Audio - USB Audio Device
                      Generic USB Audio at usb-0000:00:14.0-5, full speed
```

### Detecting Channels and Sample Rates

To list the supported number of channels and samples use `pactl` command:

```bash
pactl list sinks | grep -i 48000 | uniq
    Sample Specification: s24-32le 2ch 48000Hz
```

### Verify Sample Rate Support

To show the supported sample rates for a specific sound card codec, you can also inspect the codec details:

```bash
cat /proc/asound/card1/codec#0 | grep -i rates
```

This will output the supported sample rates for the codec associated with `card1`.

### Differentiating Between Cards

Accessing Card 1 (sof-hda-dsp)

```bash
cat /proc/asound/cards | grep -A 1 '^ 1 '
```

Accessing Card 2 (USB Audio Device)

```bash
cat /proc/asound/cards | grep -A 1 '^ 2 '
```

### Step 3: Testing audio inside qmc

Inside qmc, run the following command:

```bash
qmc exec -t bash
bash-# podman ps
CONTAINER ID  IMAGE                           COMMAND         CREATED      STATUS      PORTS       NAMES
76dacaa9a89e  quay.io/qm-images/audio:latest  sleep infinity  7 hours ago  Up 7 hours              systemd-audio


bash-# podman exec -it systemd-audio bash

Execute the audio test within the nested container, and the sound will be output through the physical speakers of your computer—or, in this case, the car's multimedia soundbox.
bash-# speaker-test -D hw:1,0 -c 2 -r 48000
```

Params:

```bash
hw:1,0: sound card 1, device 0
-c 2: two channels (stereo)
-r 48000: sample rate of 48 kHz
```

## Device access

Configure devices exposed to qmc in a host JSON drop-in. For example, save the
following as `/etc/qmc.conf.d/60-wayland.conf`:

```json
{
  "devices": [
    {"seat": "seat0", "optional": true},
    {"source": "/dev/tty[0-7]", "optional": true}
  ]
}
```

Restart `qmc.service` after changing the configuration. See
[device configuration](../configuration.md#devices-and-seats) for path selections
and additional input or render nodes that a deployment may need.

Applications inside qmc select from those devices with their own Quadlet
`AddDevice=` entries. The Wayland compositor maps the DRM and input device
nodes exposed inside qmc. To give a different application GPU rendering access,
add the required render node to its Quadlet:

```ini
[Container]
AddDevice=/dev/dri/renderD128
```

## qmc sub-package ROS2

The qmc sub-package ROS2 (a.k.a "The Robot Operating System" or middleware for robots) is widely used by open-source
projects, enterprises, companies, edge env and government agencies, including NASA, to advance robotics and autonomous
systems. Enabled by Quadlet in qmc, ROS2 on top of qmc provides a secure environment where robots can operate and
communicate safely, benefiting from qmc's "Freedom from Interference" frequently tested layer. This ensures robots can
function without external interference, enhancing their reliability and security.

The types of robots compatible with this environment are extensive, ranging from medical devices and aerial drones
to aqua drones and space rockets. ROS2 within qmc supports high availability, meaning these robotic systems can
maintain continuous operations, crucial for mission-critical and industrial applications. This versatility makes it
ideal for environments that demand robust communication and operational safety, from healthcare and aerospace
to underwater exploration and autonomous land vehicles.

How to test this env?

```bash
git clone https://github.com/containers/qm.git && cd qm
make TARGETS=ros2_rolling subpackages
sudo dnf install rpmbuild/RPMS/noarch/qm_ros2_rolling-0.6.7-1.fc40.noarch.rpm  -y
sudo systemctl daemon-reload
sudo systemctl restart qmc.service  # if you have qmc already running

Testing using talker and listener examples
$host> sudo qmc exec -t bash
qmc> . /opt/ros/jazzy/setup.bash # always replace jazz with the image ROS distro
qmc> ros2 run demo_nodes_cpp talker &
qmc> ros2 run demo_nodes_cpp listener
```

## qmc sub-package KVM

The qmc sub-package KVM includes drop-in configuration that enables the integration of Kernel-based Virtual Machine
(KVM) management into the qmc container environment.
This configuration allows users to pull containerized kvm from
[qm-images-repo](https://quay.io/repository/qm-images/kvm) and run it inside qmc

There is also kvm.container which is installed as a service.

Below example step by step:

Step 1:  clone qmc repo, create rpm.

```bash
git clone https://github.com/containers/qm.git && cd qm
make TARGETS=kvm subpackages
```

Step 2: copy rpm to running machine

```bash
scp -oStrictHostKeyChecking=no -oUserKnownHostsFile=/dev/null -P 2222 rpmbuild/RPMS/noarch/qm-kvm-0.7.4-1.fc41.noarch.rpm   root@127.0.0.1:/root/
```

Step 3: ssh machine install and verify

```bash
sudo dnf install ./qm-kvm-0.7.4-1.fc41.noarch.rpm
sudo systemctl restart qmc  # if you have qmc already running
```

Step 4: verify, configuration exist

```bash
cat /usr/share/qmc/qmc.conf.d/60-qmc-kvm.conf
qmc inspect --field devices

 ls -ltr /etc/qmc/containers/systemd/
total 12
-rw-r--r--. 1 root root  91 Jan  1  1970 nginx.container
-rw-r--r--. 1 root root 188 Jul 21  2023 kvm.container

[root@localhost ~]# qmc exec systemctl is-active kvm
active

[root@localhost ~]# qmc exec -t sh
sh-5.1# ssh fedora@localhost -p 2226
[fedora@ibm-p8-kvm-03-guest-02 ~]$ grep ^NAME /etc/os-release
NAME="Fedora Linux"
```

### AutoSD install

Some notes related to installing qmc on ostree AutoSD image

1. Check /var/qmc size is larger then 1.5G
2. Installing in ostree images with dnf command, requires running rpm-ostree usroverlay

In case using aib schema to build your image, verify adding the following to build command

```bash
--define 'extra_rpms=["audit","dnf","python3-gobject"] qm_varpart_relative_size=0.5'
```
