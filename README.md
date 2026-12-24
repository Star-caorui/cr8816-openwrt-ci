# Xiaomi CR8816 OpenWrt (Linux 6.18 + NSS) & Web-Recovery U-Boot CI

GitHub Actions builder for **Xiaomi CR8816** (China Unicom M79 Ver.B, Qualcomm IPQ5018 + QCN6122 + Motorcomm YT9215S, 256 MiB RAM, 128 MiB 8-bit ECC SPI-NAND):

- **U-Boot** (`.github/workflows/build-uboot.yml`): Builds `baili233/uboot-ipq5018` (`ipq5018-cr8818`) with ARM GCC 5.2.0 and runs automated binary checks.
- **OpenWrt** (`.github/workflows/build-openwrt.yml`): Builds 64-bit Linux 6.18 + Qualcomm NSS (`12.2-156`, LOW 256M profile) from `kuncy7/openwrt-nss-edma` (`c3po-tag-8021q`) with:
  - Motorcomm YT9215S `yt921x-8021q` NSS DSA tagger (ported from `kuncy7/openwrt-nss-edma#72`)
  - Hardware-verified `ipq5018-cr8816.dts` (`nand-ecc-strength = <8>`, SMEM partitions, single 2.5G `gmac1` conduit, QCN6122 reset GPIO 18, LEDs 24–27, buttons 38/28, UART 20/21)
  - Factory board data (`bdwlan.b23` + `bdwlan.b60`) packaged as `ipq-wifi-xiaomi_cr8816`
  - Built-in LuCI (zh-cn/en), `luci-app-nss`, `luci-app-sqm`, `ppp-mod-pppoe`, and a matching `gh-pages` `apk` kmod repository.

- **CR8806** (`.github/workflows/build-cr8806.yml`): Builds the stock-supported `xiaomi_cr8806` (M79, QCA8337) image from the same tree with no overlay patches, using the package set in `cr8806.config`.
