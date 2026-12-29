#!/bin/bash
# 假裝是 FFmpeg 9：1060、3060 用的是 9.0.2，拿掉了這幾個選項；開發機的舊版還收，所以要自己擋。放在 PATH 前面、取名 ffmpeg，REAL_FF＝真的那個
for a in "$@"; do case "$a" in -filter_complex_script|-filter_script|-vsync|-psnr|-map_channel) echo "Unrecognized option '${a#-}'." >&2; echo "Error splitting the argument list: Option not found" >&2; exit 8;; esac; done
exec "${REAL_FF:?}" "$@"
