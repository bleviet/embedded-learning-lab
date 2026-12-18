# Exercises

Work through these in order. Each one builds on the default lab (`make run`).
Commands prefixed with `[dom0]` run inside the emulated dom0.

## 1. Read the boot

1. Run `make run` and read the console from the top. Find:
   U-Boot loading `boot.scr` · the Xen banner · `(XEN) Loading d0 kernel` ·
   `(XEN) *** LOADING DOMAIN 0 ***` · the first `[    0.000000] Linux` line.
2. Open `work/build/boot/boot-dom0.source`. Every `fdt set /chosen/...` line
   becomes a device tree property Xen reads. Map each one to the boot log.
3. `[dom0] xl dmesg | less`: the hypervisor's own log, kept in memory.

## 2. Look at the domain from both sides

1. `[dom0] xl info`: CPU count, memory, scheduler, Xen version.
2. `[dom0] cat /proc/xen/capabilities`: the `control_d` capability is what makes this domain dom0.
3. `[dom0] dtc -I fs /proc/device-tree | less`: compare it with `work/out/virt.dts`.
   What did Xen remove or add? Look for `hypervisor`, the memory node and the GIC.

## 3. Guests with xl

1. `xl create -c /etc/xen/domu1.cfg`, then in the guest `dmesg | grep -i xen`.
2. Copy the config to `domu2.cfg`, change `name`, start both, and run `xl list` and `xl top`.
3. `xl vcpu-list`, `xl vcpu-pin domu1 0 3`: pin a vCPU, then watch `xl vcpu-list` again.
4. `xl pause` / `xl unpause` / `xl destroy`. What does the guest notice?
5. `xenstore-ls` (dom0): find the backend and frontend entries of domu1's vif and console.

## 4. dom0less

1. `make run-dom0less`. The guest boots in parallel with dom0, without any toolstack.
2. Press **Ctrl-A three times** and watch the Xen console. Input now goes to
   the guest (vpl011). Press it again to cycle on.
3. Read `config/imagebuilder/dom0less.cfg` and `work/build/boot/boot-dom0less.source`:
   find the `/chosen/domU0` node.
4. Add a second dom0less guest (`NUM_DOMUS=2`, `DOMU_*[1]`), then `make boot && make run-dom0less`.

## 5. Scheduling (important for real-time on Versal)

1. `xl cpupool-list`, `xl sched-credit2`.
2. Create a cpupool with the `null` scheduler on CPUs 2 and 3 and move a guest into it
   (`xl cpupool-create`, `xl cpupool-cpu-remove`, `xl cpupool-migrate`).
3. Try `sched=null` and `vwfi=native` in `XEN_EXTRA_CMD`, then `make boot`.
   These are the usual settings for low-latency Versal designs.

## 6. Change the system

1. Turn something off in `config/xen/xen-lab.config`, run `make xen boot`, and observe the difference.
2. Add a package to `DOM0_EXTRA_PKGS` in `config/local.env`, then `make rootfs boot`.

## 7. Towards real Versal Gen 2

1. Run `qemu-system-aarch64 -M amd-versal2-virt -M dumpdtb=v2.dtb` and
   `dtc -I dtb -O dts v2.dtb | less`. Compare the memory map, UARTs and GIC with `virt`.
2. Read AMD's Xen documentation for Versal (search "Xen hypervisor Versal
   AMD wiki"): cache coloring, static memory, passthrough of PL devices.
3. Look at AMD's Yocto layers (meta-xilinx, meta-virtualization) and the
   VEK385 machine configuration.
