#!/system/bin/sh
# Persist kernel + TWRP logs into the unused tail of the misc partition.
# MTK cold reset destroys ramoops, so this is the only post-crash evidence.
# Also clears the bootloader BCB so a recovery crash cannot loop.

DEV=/dev/block/platform/bootdevice/by-name/misc
TB=/system/bin/toybox

# wait for ueventd to publish the by-name link
i=0
while [ ! -e "$DEV" ] && [ $i -lt 60 ]; do
  $TB sleep 1
  i=$((i + 1))
done
[ -e "$DEV" ] || exit 0

# BCB must never carry boot-recovery when userspace dies
$TB dd if=/dev/zero of="$DEV" bs=4096 count=2 2>/dev/null

while true; do
  $TB dmesg > /tmp/klog.txt 2>/dev/null
  $TB tail -c 120000 /tmp/klog.txt > /tmp/klog.tail 2>/dev/null
  $TB dd if=/tmp/klog.tail of="$DEV" bs=4096 seek=16 conv=notrunc 2>/dev/null
  if [ -s /tmp/recovery.log ]; then
    $TB tail -c 120000 /tmp/recovery.log > /tmp/twrp.tail 2>/dev/null
    $TB dd if=/tmp/twrp.tail of="$DEV" bs=4096 seek=48 conv=notrunc 2>/dev/null
  fi
  $TB sleep 1
done
