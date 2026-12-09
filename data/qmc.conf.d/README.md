# Outer QM device configuration

The KVM, sound and video packages install their respective JSON defaults into
`/usr/share/qmc/qmc.conf.d`. Application Quadlets remain inside QM.

`60-qmc-window-manager.conf` is an optional TTY example. Copy it to
`/etc/qmc.conf.d` on the host when QM needs virtual terminals. To select a
Wayland seat as well, add a `devices` entry with `"seat": "seat0"` and
`"optional": true`. Add common input and render nodes explicitly when access
independent of the seat selection is required:

```json
{
  "devices": [
    {"seat": "seat0", "optional": true},
    {"source": "/dev/input/event[0-9]*", "optional": true},
    {"source": "/dev/input/mice*", "optional": true},
    {"source": "/dev/input/mouse[0-9]*", "optional": true},
    {"source": "/dev/dri/render*", "optional": true}
  ]
}
```

Selections are expanded at QM startup. Restart `qmc.service` after changing
configuration or the host device set.
