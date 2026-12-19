#!/usr/bin/env python3
"""Apply Xiaomi CR8816 (M79 Ver.B, YT9215S, 8-bit ECC) support onto kuncy7/openwrt-nss-edma."""

import os
import shutil
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OWRT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")


def replace_once(rel_path: str, old: str, new: str) -> None:
    p = os.path.join(OWRT, rel_path)
    with open(p, "r", encoding="utf-8") as f:
        text = f.read()
    if new in text:
        print(f"  [skip already patched] {rel_path}")
        return
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{rel_path}: expected 1 match for target snippet, found {count}:\n{old}")
    with open(p, "w", encoding="utf-8") as f:
        f.write(text.replace(old, new, 1))
    print(f"  [patched] {rel_path}")


def append_once(rel_path: str, block: str, marker: str) -> None:
    p = os.path.join(OWRT, rel_path)
    with open(p, "r", encoding="utf-8") as f:
        text = f.read()
    if marker in text:
        print(f"  [skip already appended] {rel_path}")
        return
    if not text.endswith("\n"):
        text += "\n"
    with open(p, "w", encoding="utf-8") as f:
        f.write(text + block)
    print(f"  [appended] {rel_path}")


def main() -> None:
    print(f"Applying Xiaomi CR8816 overlay to {OWRT} ...")

    # 1. Copy YT9215S 802.1Q tagger patch (from kuncy7 PR #72)
    shutil.copy2(
        os.path.join(SCRIPT_DIR, "patches", "0980-net-dsa-yt921x-add-the-yt921x-8021q-tagging-mode.patch"),
        os.path.join(OWRT, "target/linux/qualcommax/patches-6.18/0980-net-dsa-yt921x-add-the-yt921x-8021q-tagging-mode.patch"),
    )
    print("  [copied] target/linux/qualcommax/patches-6.18/0980-net-dsa-yt921x-add-the-yt921x-8021q-tagging-mode.patch")

    # 2. Copy CR8816 DTS
    shutil.copy2(
        os.path.join(SCRIPT_DIR, "dts", "ipq5018-cr8816.dts"),
        os.path.join(OWRT, "target/linux/qualcommax/dts/ipq5018-cr8816.dts"),
    )
    print("  [copied] target/linux/qualcommax/dts/ipq5018-cr8816.dts")

    # 3. Copy CR8816 factory BDF board-2.bin files
    for chip in ("ipq5018", "qcn6122"):
        fn = f"board-xiaomi_cr8816.{chip}"
        shutil.copy2(
            os.path.join(SCRIPT_DIR, "bdfs", fn),
            os.path.join(OWRT, "package/firmware/ipq-wifi/files", fn),
        )
        print(f"  [copied] package/firmware/ipq-wifi/files/{fn}")

    # 4. Register ipq-wifi-xiaomi_cr8816
    replace_once(
        "package/firmware/ipq-wifi/Makefile",
        "\txiaomi_cr8806 \\\n",
        "\txiaomi_cr8806 \\\n\txiaomi_cr8816 \\\n",
    )
    replace_once(
        "package/firmware/ipq-wifi/Makefile",
        "$(eval $(call generate-ipq-wifi-package,xiaomi_cr8806,Xiaomi CR8806))\n",
        "$(eval $(call generate-ipq-wifi-package,xiaomi_cr8806,Xiaomi CR8806))\n"
        "$(eval $(call generate-ipq-wifi-package,xiaomi_cr8816,Xiaomi CR8816))\n",
    )

    # 5. Wire YT9215S into NSS C-3PO DSA helpers
    replace_once(
        "package/nss/nss-tools/files/functions.sh",
        "\t\tan8855-switch) echo an8855-8021q; return 0 ;;\n",
        "\t\tan8855-switch) echo an8855-8021q; return 0 ;;\n"
        "\t\tyt921x) echo yt921x-8021q; return 0 ;;\n",
    )
    replace_once(
        "package/nss/nss-tools/files/nss-dwmac.defaults",
        "\t\t /sys/bus/mdio_bus/drivers/an8855/*mdio*; do\n",
        "\t\t /sys/bus/mdio_bus/drivers/an8855/*mdio* \\\n"
        "\t\t /sys/bus/mdio_bus/drivers/yt921x/*mdio*; do\n",
    )

    # 6. Kernel configs (qualcommax base + ipq50xx subtarget)
    replace_once(
        "target/linux/qualcommax/config-6.18",
        "# CONFIG_NET_DSA_TAG_AN8855_8021Q is not set\n",
        "# CONFIG_NET_DSA_TAG_AN8855_8021Q is not set\n"
        "# CONFIG_NET_DSA_TAG_YT921X_8021Q is not set\n",
    )
    append_once(
        "target/linux/qualcommax/ipq50xx/config-default",
        "CONFIG_NET_DSA_YT92XX=y\n"
        "CONFIG_NET_DSA_TAG_YT921X=y\n"
        "CONFIG_NET_DSA_TAG_YT922X=y\n"
        "CONFIG_NET_DSA_TAG_YT921X_8021Q=y\n",
        "CONFIG_NET_DSA_TAG_YT921X_8021Q=y",
    )

    # 7. Device definition in ipq50xx.mk
    append_once(
        "target/linux/qualcommax/image/ipq50xx.mk",
        "\ndefine Device/xiaomi_cr8816\n"
        "\t$(call Device/FitImage)\n"
        "\t$(call Device/UbiFit)\n"
        "\tDEVICE_VENDOR := Xiaomi\n"
        "\tDEVICE_MODEL := CR8816\n"
        "\tDEVICE_VARIANT := M79 YT9215S\n"
        "\tDEVICE_DTS := ipq5018-cr8816\n"
        "\tDEVICE_DTS_CONFIG := config@mp03.3\n"
        "\tSOC := ipq5018\n"
        "\tBLOCKSIZE := 128k\n"
        "\tPAGESIZE := 2048\n"
        "\tNAND_SIZE := 128m\n"
        "\tDEVICE_PACKAGES := \\\n"
        "\t\tath11k-firmware-ipq5018-qcn6122 \\\n"
        "\t\tipq-wifi-xiaomi_cr8816\n"
        "endef\n"
        "TARGET_DEVICES += xiaomi_cr8816\n",
        "define Device/xiaomi_cr8816",
    )

    # 8. Board scripts: LEDs, network, ath11k caldata, ECM GRO fix, sysupgrade, uboot-envtools
    replace_once(
        "target/linux/qualcommax/ipq50xx/base-files/etc/board.d/01_leds",
        "xiaomi,cr8806|\\\n",
        "xiaomi,cr8806|\\\nxiaomi,cr8816|\\\n",
    )
    replace_once(
        "target/linux/qualcommax/ipq50xx/base-files/etc/board.d/02_network",
        "\txiaomi,ax6000)\n",
        "\txiaomi,ax6000|\\\n\txiaomi,cr8816)\n",
    )
    replace_once(
        "target/linux/qualcommax/ipq50xx/base-files/etc/hotplug.d/firmware/11-ath11k-caldata",
        "\txiaomi,cr8806|\\\n\txiaomi,ra80|\\\n\txiaomi,redmi-ax3000-ubootmod|\\\n\txiaomi,redmi-ax5400)\n",
        "\txiaomi,cr8806|\\\n\txiaomi,cr8816|\\\n\txiaomi,ra80|\\\n\txiaomi,redmi-ax3000-ubootmod|\\\n\txiaomi,redmi-ax5400)\n",
    )
    replace_once(
        "target/linux/qualcommax/ipq50xx/base-files/etc/hotplug.d/firmware/11-ath11k-caldata",
        "\txiaomi,cr8806|\\\n\txiaomi,ra80|\\\n\txiaomi,redmi-ax3000-ubootmod)\n\t\tcaldata_extract \"0:art\" 0x26800 0x20000\n\t\t;;\n",
        "\txiaomi,cr8816)\n\t\tcaldata_extract \"0:art\" 0x26800 0x20000\n\t\t# Clear ANTENNACHAIN_AXIS_Z byte (0x03 -> 0x00) for WLAN.HK.2.7 QCN6122 FW\n\t\tcaldata_patch_data \"0000\" 0x45c 0xa\n\t\t;;\n"
        "\txiaomi,cr8806|\\\n\txiaomi,ra80|\\\n\txiaomi,redmi-ax3000-ubootmod)\n\t\tcaldata_extract \"0:art\" 0x26800 0x20000\n\t\t;;\n",
    )
    replace_once(
        "target/linux/qualcommax/ipq50xx/base-files/etc/uci-defaults/15_cr8806_ecm_gro_list",
        "xiaomi,cr8806|xiaomi,redmi-ax3000-ubootmod) ;;\n",
        "xiaomi,cr8806|xiaomi,cr8816|xiaomi,redmi-ax3000-ubootmod) ;;\n",
    )
    replace_once(
        "target/linux/qualcommax/ipq50xx/base-files/lib/upgrade/platform.sh",
        "\tzte,t5400)\n\t\tCI_UBIPART=\"rootfs\"\n\t\tnand_do_upgrade \"$1\"\n\t\t;;\n",
        "\txiaomi,cr8816|\\\n\tzte,t5400)\n\t\tCI_UBIPART=\"rootfs\"\n\t\tnand_do_upgrade \"$1\"\n\t\t;;\n",
    )
    replace_once(
        "package/boot/uboot-tools/uboot-envtools/files/qualcommax_ipq50xx",
        "xiaomi,cr8806|\\\n",
        "xiaomi,cr8816)\n"
        "\tubootenv_add_mtd \"0:appsblenv\" \"0x0\" \"0x40000\" \"0x20000\"\n"
        "\tubootenv_add_sys_mtd \"bdata\" \"0x0\" \"0x10000\" \"0x20000\"\n"
        "\t;;\n"
        "xiaomi,cr8806|\\\n",
    )

    print("All Xiaomi CR8816 patches applied cleanly!")


if __name__ == "__main__":
    main()
