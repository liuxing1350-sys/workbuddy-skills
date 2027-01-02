# -*- coding: utf-8 -*-
"""合成真实感「踩雪嘎吱嘎吱」脚步音效（WAV，32kHz 立体声）。
用法: python make_crunch_audio.py <输出.wav> [时长秒] [种子]
"""
import sys, wave
import numpy as np

SR = 32000


def band_noise(n, rng, lo=900, hi=6500):
    """一阶高通 + 一阶低通近似带通，得到雪晶碎裂的沙沙/嘎吱频段。"""
    x = rng.normal(0, 1, n + 2).astype(np.float32)
    hp = x[2:] - 0.92 * x[1:-1]          # 高通，突出中高频
    # 低通平滑
    a = np.exp(-2 * np.pi * hi / SR)
    y = np.zeros_like(hp)
    acc = 0.0
    for i in range(len(hp)):
        acc = a * acc + (1 - a) * hp[i]
        y[i] = acc
    # 再做一点 800Hz 以下衰减
    b = np.exp(-2 * np.pi * lo / SR)
    lp = np.zeros_like(y)
    acc2 = 0.0
    for i in range(len(y)):
        acc2 = b * acc2 + (1 - b) * y[i]
        lp[i] = y[i] - acc2
    return lp / (np.std(lp) + 1e-6)


def one_step(rng, amp=1.0):
    """单步踩雪：压实雪的低频噗声 + 高频嘎吱擦雪 + 数个冰晶爆裂脉冲。"""
    dur = 0.20
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    noise = band_noise(n, rng)

    # 主体：快起慢落，前 10ms 压实，随后 150ms 嘎吱摩擦
    env = (1 - np.exp(-t / 0.008)) * np.exp(-t / 0.055)
    body = noise * env * 0.62

    # 2~4 个细碎冰晶爆裂声（crackle）
    crack = np.zeros(n, dtype=np.float32)
    for _ in range(rng.integers(2, 5)):
        s = int(rng.uniform(0.005, 0.085) * SR)
        L = int(rng.uniform(0.004, 0.012) * SR)
        e = min(n, s + L)
        if e <= s:
            continue
        tt = np.arange(e - s, dtype=np.float32) / SR
        cenv = np.exp(-tt / (L / SR * 0.35))
        crack[s:e] += rng.normal(0, 1, e - s).astype(np.float32) * cenv * rng.uniform(0.35, 0.75)
    crack = crack * 0.30

    # 鞋底压进松雪的轻微低频噗声
    thump = np.sin(2 * np.pi * rng.uniform(95, 140) * t) * np.exp(-t / 0.028) * 0.16

    sig = (body + crack + thump) * amp
    return np.clip(sig, -1.0, 1.0)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else r"F:/Temp/crunch.wav"
    dur = float(sys.argv[2]) if len(sys.argv) > 2 else 5.2
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 42
    rng = np.random.default_rng(seed)
    N = int(SR * dur)
    left = np.zeros(N, dtype=np.float32)
    right = np.zeros(N, dtype=np.float32)

    step_t = 0.14
    step_i = 0
    while step_t < dur - 0.05:
        s = int(step_t * SR)
        sig = one_step(rng, amp=rng.uniform(0.72, 1.0))
        e = min(N, s + len(sig))
        # 左右脚交替声像，略带随机
        pan = 0.5 + (0.14 if step_i % 2 == 0 else -0.14) + rng.uniform(-0.05, 0.05)
        left[s:e] += sig[:e - s] * np.sqrt(1 - pan)
        right[s:e] += sig[:e - s] * np.sqrt(pan)
        step_t += rng.uniform(0.33, 0.39)   # 慢跑步频 ≈ 2.7 步/秒
        step_i += 1

    # 轻微房间/雪地空气感：极短尾音反射
    for dly, g in [(0.028, 0.10), (0.061, 0.05)]:
        k = int(dly * SR)
        left[k:] += left[:-k] * g
        right[k:] += right[:-k] * g

    stereo = np.stack([left, right], axis=1)
    peak = np.max(np.abs(stereo)) + 1e-6
    stereo = stereo / peak * 0.65
    pcm = (stereo * 32767).astype(np.int16)
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("WAV", out, "dur", dur, "steps", step_i, "peak", round(float(peak), 3))


if __name__ == "__main__":
    main()
