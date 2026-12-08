MKBOOTIMG := device/samsung/f22/mkbootimg
SLIM_RAMDISK_TOOL := device/samsung/f22/tools/slim_ramdisk.py
RECOVERY_RAMDISK_SLIM := $(PRODUCT_OUT)/ramdisk-recovery-slim.img

FLASH_IMAGE_TARGET ?= $(PRODUCT_OUT)/recovery.tar

$(INSTALLED_BOOTIMAGE_TARGET): $(MKBOOTIMG) $(INTERNAL_BOOTIMAGE_FILES) $(BOOTIMAGE_EXTRA_DEPS)
	$(call pretty,"Target boot image: $@")
	$(hide) $(MKBOOTIMG) $(INTERNAL_BOOTIMAGE_ARGS) $(INTERNAL_MKBOOTIMG_VERSION_ARGS) $(BOARD_MKBOOTIMG_ARGS) --output $@
	$(hide) echo -n "SEANDROIDENFORCE" >> $@
	@echo "Made boot image: $@"

$(RECOVERY_RAMDISK_SLIM): $(recovery_ramdisk) $(SLIM_RAMDISK_TOOL)
	@echo "----- Slimming recovery ramdisk ------"
	$(hide) python3 $(SLIM_RAMDISK_TOOL) $< $@

$(INSTALLED_RECOVERYIMAGE_TARGET): $(MKBOOTIMG) $(RECOVERY_RAMDISK_SLIM) $(recovery_kernel) $(RECOVERYIMAGE_EXTRA_DEPS)
	@echo "----- Making recovery image ------"
	$(hide) $(MKBOOTIMG) $(subst $(recovery_ramdisk),$(RECOVERY_RAMDISK_SLIM),$(INTERNAL_RECOVERYIMAGE_ARGS)) $(INTERNAL_MKBOOTIMG_VERSION_ARGS) $(BOARD_MKBOOTIMG_ARGS) --output $@
	@echo "----- Lying about SEAndroid state to Samsung bootloader ------"
	$(hide) echo -n "SEANDROIDENFORCE" >> $@
	@echo "----- Checking recovery image fits the partition ------"
	$(hide) size=$$(wc -c < $@); limit=$(BOARD_RECOVERYIMAGE_PARTITION_SIZE); \
		echo "recovery.img: $$size bytes (limit $$limit)"; \
		if [ $$size -gt $$limit ]; then \
			echo "ERROR: recovery.img exceeds partition by $$((size - limit)) bytes"; \
			rm -f $@; \
			exit 1; \
		fi
	@echo "Made recovery image: $@"
	$(hide) /usr/bin/tar --format=ustar -C $(PRODUCT_OUT) -c recovery.img > $(FLASH_IMAGE_TARGET)
	@echo "Made flashable $(FLASH_IMAGE_TARGET): $@"
