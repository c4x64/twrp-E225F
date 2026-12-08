from pathlib import Path
def replace_once(s, old, new, label):
    if old not in s:
        raise SystemExit(f"missing pattern for {label}")
    return s.replace(old,new,1)

def patch(root):
    root=Path(root)

    # twrp.cpp diagnostics + graphics check
    p=root/'twrp.cpp'; s=p.read_text()
    s=replace_once(s,'#include <stdio.h>\n#include <stdlib.h>','#include <errno.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>','twrp includes')
    s=replace_once(s,
'''\t// Set up temporary log file (/tmp/recovery.log)
\tfreopen(TMP_LOG_FILE, "a", stdout);
\tsetbuf(stdout, NULL);
\tfreopen(TMP_LOG_FILE, "a", stderr);
\tsetbuf(stderr, NULL);''',
'''\t// Set up temporary log file (/tmp/recovery.log); preserve bootstrap errno
\t// because stdout/stderr may no longer be usable if log creation failed.
\tmkdir("/tmp", 0755);
\tif (freopen(TMP_LOG_FILE, "a", stdout) == NULL) {
\t\tint log_errno = errno;
\t\t(void)dprintf(STDERR_FILENO,
\t\t\t"TWRP-DBG: freopen(%s, stdout) failed errno=%d (%s); /tmp_writable=%d tmp_errno=%d\\n",
\t\t\tTMP_LOG_FILE, log_errno, strerror(log_errno),
\t\t\taccess("/tmp", W_OK) == 0 ? 1 : 0, errno);
\t} else {
\t\tsetbuf(stdout, NULL);
\t}
\tif (freopen(TMP_LOG_FILE, "a", stderr) == NULL) {
\t\tint log_errno = errno;
\t\t(void)dprintf(STDERR_FILENO,
\t\t\t"TWRP-DBG: freopen(%s, stderr) failed errno=%d (%s)\\n",
\t\t\tTMP_LOG_FILE, log_errno, strerror(log_errno));
\t} else {
\t\tsetbuf(stderr, NULL);
\t}''','freopen')
    s=replace_once(s,'''\tprintf("Starting the UI...\\n");
\tgui_init();''','''\tprintf("Starting the UI...\\n");
\tif (gui_init() != 0) {
\t\tLOGERR("Failed to initialize recovery graphics.\\n");
\t\treturn EXIT_FAILURE;
\t}''','gui_init')
    p.write_text(s)

    # partitionmanager.cpp robustness + diagnostics
    p=root/'partitionmanager.cpp'; s=p.read_text()
    s=replace_once(s,
'''\tfstabFile = fopen(Fstab_Filename.c_str(), "rt");
\tif (!parse_userdata && fstabFile == NULL) {
\t\tLOGERR("Critical Error: Unable to open fstab at '%s'.\\n", Fstab_Filename.c_str());
\t\treturn false;
\t} else
\t\tLOGINFO("Reading %s\\n", Fstab_Filename.c_str());''',
'''\tfstabFile = fopen(Fstab_Filename.c_str(), "rt");
\tif (fstabFile == NULL) {
\t\tLOGERR("Critical Error: Unable to open fstab at '%s' (errno=%d: %s).\\n",
\t\t\tFstab_Filename.c_str(), errno, strerror(errno));
\t\treturn false;
\t}
\tLOGINFO("Reading %s\\n", Fstab_Filename.c_str());''','Process_Fstab fopen')
    s=replace_once(s,
'''    fstab.emplace_back(fstabEntry);
    if (!fs_mgr_update_logical_partition(&fstabEntry)) {
        LOGINFO("unable to update logical partition: %s\\n", twrpPart->Get_Mount_Point().c_str());
        return false;
    }

\twhile (access(fstabEntry.blk_device.c_str(), F_OK) != 0) {
\t\tusleep(100);
\t}''',
'''    fstab.emplace_back(fstabEntry);
    if (!fs_mgr_update_logical_partition(&fstabEntry)) {
        LOGERR("unable to update logical partition: %s (device=%s)\\n",
            twrpPart->Get_Mount_Point().c_str(), blk_device_partition.c_str());
        return false;
    }

    const int poll_us = 1000;
    const int timeout_us = 5000000;
    int waited_us = 0;
\twhile (access(fstabEntry.blk_device.c_str(), F_OK) != 0) {
        if (waited_us >= timeout_us) {
            LOGERR("timeout waiting for logical partition %s at %s (mount=%s, super=%s)\\n",
                bare_partition_name.c_str(), fstabEntry.blk_device.c_str(),
                twrpPart->Get_Mount_Point().c_str(), PartitionManager.Get_Super_Partition().c_str());
            return false;
        }
\t\tusleep(poll_us);
        waited_us += poll_us;
\t}''','PrepareSuperVolume wait')
    s=replace_once(s,
'''\t\t\tif (partition->Is_Super && !Prepare_Super_Volume(partition)) {
\t\t\t\tgoto clear;
\t\t\t}''',
'''\t\t\tif (partition->Is_Super && !Prepare_Super_Volume(partition)) {
\t\t\t\tLOGERR("Failed to prepare logical partition '%s'; dropping it.\\n",
\t\t\t\t\tpartition->Mount_Point.c_str());
\t\t\t\tgoto clear;
\t\t\t}''','PrepareSuperVolume caller')
    s=replace_once(s,
'''\t\t\t\tif (ioctl(fd, BLKROSET, &OFF) == -1) {
\t\t\t\t\tLOGERR("Unable to unlock %s: %s\\n", block_device.c_str());
\t\t\t\t\tcontinue;
\t\t\t\t}
\t\t\t\tclose(fd);''',
'''\t\t\t\tif (ioctl(fd, BLKROSET, &OFF) == -1) {
\t\t\t\t\tint ioctl_errno = errno;
\t\t\t\t\tLOGERR("Unable to unlock %s: %s\\n", block_device.c_str(), strerror(ioctl_errno));
\t\t\t\t\tclose(fd);
\t\t\t\t\tcontinue;
\t\t\t\t}
\t\t\t\tclose(fd);''','Unlock block')
    p.write_text(s)

    # gui_init propagate gr_init failure
    p=root/'gui/gui.cpp'; s=p.read_text()
    s=replace_once(s,
'''extern "C" int gui_init(void)
{
\tgr_init();''',
'''extern "C" int gui_init(void)
{
\tint gr_result = gr_init();
\tif (gr_result != 0) {
\t\tfprintf(stderr, "gr_init failed: %d; no framebuffer/DRM backend\\n", gr_result);
\t\treturn gr_result;
\t}''','gui_init gr_init')
    p.write_text(s)

    # gr_flip null safety
    p=root/'minuitwrp/graphics.cpp'; s=p.read_text()
    s=replace_once(s,
'''void gr_flip() {
    gr_draw = gr_backend->flip(gr_backend);''',
'''void gr_flip() {
    if (!gr_backend)
        return;
    gr_draw = gr_backend->flip(gr_backend);
    if (!gr_draw)
        return;''','gr_flip null checks')
    p.write_text(s)

patch(Path('bootable/recovery'))

f22_init = Path('device/samsung/f22/recovery/root/init.recovery.mt6769t.rc')
if f22_init.exists():
    inc = f22_init.read_text()
    if 'siop_level' not in inc:
        inc = inc.replace('on boot\n', 'on boot\n    write /sys/class/power_supply/battery/siop_level 0\n', 1)
        f22_init.write_text(inc)

de_xml = Path('bootable/recovery/gui/theme/common/languages/de.xml')
if de_xml.exists():
    s = de_xml.read_text()
    old = 'name="install_reboot"version='
    if old in s:
        de_xml.write_text(s.replace(old, 'name="install_reboot" version='))
