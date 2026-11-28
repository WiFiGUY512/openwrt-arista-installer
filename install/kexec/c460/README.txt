kexec for the C-460's RAM installer (arista-field boot_installer_kexec)

Arista's C-460 firmware (18.2.0-32, Linux 5.4.213) has no kexec but loads unsigned
modules.  These three files let its running kernel load the OpenWrt installer into
RAM and jump to it, with no write to the AP's flash or boot environment:

  kexec_mod_arm64.ko  kexec_mod.ko   kexec as a module (github.com/fabianishere/kexec-mod,
                                     GPL-2.0, with three fixes for Linux 5.4 on arm64),
                                     vermagic "5.4.213 SMP preempt mod_unload aarch64"
  kexec                              kexec-tools 2.0.32 (GPL-2.0), static aarch64, with
                                     kexec_load()/reboot(KEXEC) routed to /dev/kexec

arista-field downloads them when it installs a C-460, checks each against SHA256SUMS,
and refuses them if the AP's kernel (uname -r) differs from the modules' vermagic.

Their complete source, the patches and the build script: kexec-c460-source.tar.xz.
