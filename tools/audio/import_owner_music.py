"""Chép nhạc của chủ dự án (bản phối không lời do chủ dự án làm/ sở hữu) vào game/audio/ ở dạng gọn.

Máy dựng không có bộ mã hoá OGG/MP3 (không ffmpeg, không soundfile) nên giữ WAV nhưng:
  * 24-bit 44.1 kHz → 16-bit 32 kHz stereo (cùng chuẩn với music_village.wav), dither TPDF;
  * cắt khoảng lặng cuối bài (< -50 dBFS), fade 5 ms hai đầu;
  * chuẩn hoá RMS về -18 dBFS (ngang nhạc nền cũ, đỉnh luôn < -1 dBFS);
  * ghi chunk 'smpl' (loop forward 0 → hết) để Godot tự bật loop khi import;
  * file .import đặt compress/mode=2 (QOA) → bản import trong .godot/ và bản export nhỏ ~5 lần.

Chạy:  python tools/audio/import_owner_music.py <project_root> [<thư mục nguồn>]
Thư mục nguồn mặc định: D:/SoundGame/output
"""
from __future__ import annotations

import os
import sys
import wave

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dsp  # noqa: E402

OUT_SR = 32000
TARGET_RMS_DB = -18.0
CEILING_DB = -1.0
SILENCE_DB = -50.0

# (file nguồn tương đối với thư mục nguồn, tên file trong game/audio/ không đuôi)
TRACKS = [
	("Ve_mien_tay_Remix_DanBau_84BPM_Em.wav", "music_ve_mien_tay"),
	("AoMoiCaMau/Ao_moi_Ca_Mau_KhongLoi_76BPM.wav", "music_ao_moi_ca_mau"),
	("BacLieuHoaiCo/Bac_Lieu_Hoai_Co_KhongLoi_70BPM.wav", "music_bac_lieu_hoai_co"),
	("SocSoBaySocTrang/Soc_So_Bay_Soc_Trang_KhongLoi_96BPM_Dm.wav", "music_soc_so_bai_soc_trang"),
]

IMPORT_TEMPLATE = """[remap]

importer="wav"
type="AudioStreamWAV"

[deps]

source_file="res://game/audio/{name}.wav"

[params]

force/8_bit=false
force/mono=false
force/max_rate=false
force/max_rate_hz=44100
edit/trim=false
edit/normalize=false
edit/loop_mode=0
edit/loop_begin=0
edit/loop_end=-1
compress/mode=2
"""


def read_pcm(path: str) -> tuple[int, np.ndarray]:
	"""WAV PCM 16/24/32-bit → (sr, mảng (ch, n) float trong [-1, 1])."""
	with wave.open(path, "rb") as w:
		ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
		raw = np.frombuffer(w.readframes(n), np.uint8)
	if sw == 2:
		v = raw.view("<i2").astype(np.float64) / 32768.0
	elif sw == 3:
		b = raw.reshape(-1, 3).astype(np.int32)
		v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
		v = np.where(v >= 1 << 23, v - (1 << 24), v).astype(np.float64) / float(1 << 23)
	elif sw == 4:
		v = raw.view("<i4").astype(np.float64) / 2147483648.0
	else:
		raise ValueError("unsupported sample width %d in %s" % (sw, path))
	return sr, v.reshape(-1, ch).T


def convert(src: str, dst_wav: str) -> None:
	sr, x = read_pcm(src)
	if x.shape[0] == 1:
		x = np.vstack([x, x])
	if sr != OUT_SR:
		g = np.gcd(sr, OUT_SR)
		x = signal.resample_poly(x, OUT_SR // g, sr // g, axis=1)
	env = np.max(np.abs(x), axis=0)
	loud = np.nonzero(env > dsp.db_to_lin(SILENCE_DB))[0]
	end = min(x.shape[1], int(loud[-1]) + int(0.25 * OUT_SR)) if loud.size else x.shape[1]
	x = x[:, :end]
	x = x - np.mean(x, axis=1, keepdims=True)
	gain = dsp.db_to_lin(TARGET_RMS_DB - dsp.rms_db(x))
	gain = min(gain, dsp.db_to_lin(CEILING_DB) / (np.max(np.abs(x)) + 1e-12))
	x = dsp.fades(x * gain, OUT_SR, 0.005, 0.005)
	dsp.write_wav(dst_wav, x, OUT_SR, loop=True, seed=len(os.path.basename(dst_wav)))
	print("%-32s %6.1fs  rms %.1f dB  peak %.1f dB  %.1f MB" % (os.path.basename(dst_wav), x.shape[1] / OUT_SR,
		dsp.rms_db(x), dsp.peak_db(x), os.path.getsize(dst_wav) / 1e6))


def main() -> None:
	if len(sys.argv) < 2:
		print(__doc__)
		sys.exit(1)
	root = sys.argv[1]
	src_dir = sys.argv[2] if len(sys.argv) > 2 else "D:/SoundGame/output"
	out_dir = os.path.join(root, "game", "audio")
	for rel, name in TRACKS:
		src = os.path.join(src_dir, rel)
		if not os.path.exists(src):
			print("MISSING", src)
			continue
		convert(src, os.path.join(out_dir, name + ".wav"))
		imp = os.path.join(out_dir, name + ".wav.import")
		if not os.path.exists(imp): # giữ uid nếu đã import trước đó
			with open(imp, "w", encoding="utf-8", newline="\n") as f:
				f.write(IMPORT_TEMPLATE.format(name=name))


if __name__ == "__main__":
	main()
