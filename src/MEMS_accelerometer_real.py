"""
=====================================================================
MEMS加速度计 — 真实数据实验版本（三传感器）
课程：智能传感与信号处理 (SDM273)

功能：
  1. 读取真实采集的三传感器 CSV 数据
  2. 对真实数据进行 FFT 频谱分析
  3. 运行异常检测（Z-score / 差分阈值 / 固定阈值）
  4. 多传感器融合分析

文件命名约定：
  real_accel_triple.csv        — Normal（静止基线）
  real_accel_triple_impact.csv — Impact（敲击异常）
  real_accel_triple_loose.csv  — Loose（松动异常）

运行方式：python MEMS_accelerometer_real.py
=====================================================================
"""

import numpy as np
import matplotlib.pyplot as plt
import os

from mems_utils import (
    ensure_dir, trailing_mean_std, save_fig, load_csv_trim,
    sliding_window_zscore, robust_fusion_with_outlier_rejection,
)

# ===================== 配置区 =====================
FS = 500
T = 5
N = FS * T
BASE_DIR = os.path.dirname(__file__)
DATA_DIR = ensure_dir(os.path.join(BASE_DIR, 'data'))
FIG_DIR = ensure_dir(os.path.join(BASE_DIR, 'figures_real'))

# 三传感器数据文件
REAL_FILES = {
    'Normal': os.path.join(BASE_DIR, 'real_accel_triple.csv'),
    'Impact': os.path.join(BASE_DIR, 'real_accel_triple_impact.csv'),
    'Loose':  os.path.join(BASE_DIR, 'real_accel_triple_loose.csv'),
}

# 分析模式: 'single'（单传感器分析）或 'fusion'（多传感器融合）
MODE = 'fusion'
# ==================================================


def load_scenario(label):
    """加载指定场景的 CSV 数据，返回 (t, data_matrix)"""
    path = REAL_FILES.get(label)
    if not path or not os.path.exists(path):
        print(f"[跳过] 未找到 {label} 数据: {path}")
        return None, None

    mat = np.loadtxt(path, delimiter=',', skiprows=1)
    if mat.ndim == 1:
        mat = mat.reshape(-1, 1)
    if len(mat) > N:
        mat = mat[:N, :]
    elif len(mat) < N:
        mat = np.vstack([mat, np.zeros((N - len(mat), mat.shape[1]))])

    t = np.linspace(0, T, len(mat), endpoint=False)
    return t, mat


def task1_spectrum(x, label=''):
    """频谱分析"""
    print(f"\n  --- 频谱分析 ({label}) ---")
    t = np.linspace(0, T, N, endpoint=False)
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(N, d=1.0 / FS)
    magnitude = np.abs(X) / N * 2

    peak_idx = np.argmax(magnitude[1:]) + 1
    print(f"  频谱峰值频率: {freqs[peak_idx]:.2f} Hz (幅值={magnitude[peak_idx]:.4f}g)")

    fig, axes = plt.subplots(2, 1, figsize=(12, 8))
    axes[0].plot(t, x, 'b-', linewidth=0.6)
    axes[0].set_xlabel('时间 (s)')
    axes[0].set_ylabel('加速度 (g)')
    axes[0].set_title(f'{label} — 时域波形')
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(freqs[1:], magnitude[1:], 'r-', linewidth=0.8)
    axes[1].set_xlabel('频率 (Hz)')
    axes[1].set_ylabel('幅值')
    axes[1].set_title(f'{label} — 频谱分析 (FFT)')
    axes[1].set_xlim(0, FS / 2)
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()
    save_fig(fig, os.path.join(FIG_DIR, f'Fig_real_spectrum_{label}.png'))
    return freqs[peak_idx]


def task2_anomaly_detection(x_normal, x_anomaly, label=''):
    """异常检测：以 normal 为基线，对 anomaly 数据做检测"""
    print(f"\n  --- 异常检测 ({label}) ---")
    t = np.linspace(0, T, N, endpoint=False)
    win = 50

    # 基于 normal 数据确定阈值
    norm_std = np.std(x_normal)
    norm_mean = np.mean(x_normal)

    # Z-score
    win_mean, win_std = trailing_mean_std(x_anomaly, win)
    z_scores = np.zeros(N)
    z_scores[win:] = np.where(win_std[win:] > 0,
                              np.abs((x_anomaly[win:] - win_mean[win:]) / win_std[win:]), 0.0)
    anomaly_z = np.abs(z_scores) > 3.0

    # 差分阈值
    diff = np.diff(x_anomaly, prepend=x_anomaly[0])
    diff_th = 4.0 * np.std(diff[1:201])
    anomaly_d = np.abs(diff) > diff_th

    # 固定阈值（基于 normal 的统计量）
    thr = 4.0 * norm_std
    anomaly_f = np.abs(x_anomaly - norm_mean) > thr

    # 输出
    for name, det in [('Z-score', anomaly_z), ('差分阈值', anomaly_d), ('固定阈值', anomaly_f)]:
        print(f"  {name}: {np.sum(det)} 点 ({np.sum(det) / N * 100:.2f}%)")

    # 画图
    fig, axes = plt.subplots(3, 1, figsize=(12, 9), sharex=True)
    titles = [f'滑动窗口 Z-score (检出{np.sum(anomaly_z)}点)',
              f'差分阈值 (检出{np.sum(anomaly_d)}点)',
              f'固定阈值 ±{thr:.4f}g (检出{np.sum(anomaly_f)}点)']
    colors = ['#F44336', '#FF9800', '#2196F3']

    for ax, anomaly, title, color in zip(axes, [anomaly_z, anomaly_d, anomaly_f], titles, colors):
        ax.plot(t, x_anomaly, 'k-', linewidth=0.5, alpha=0.7, label='信号')
        ax.scatter(t[anomaly], x_anomaly[anomaly], color=color, s=10, zorder=5, label='检出异常')
        ax.set_ylabel('加速度 (g)')
        ax.set_title(title)
        ax.legend(loc='upper right')
        ax.grid(True, alpha=0.3)

    axes[-1].set_xlabel('时间 (s)')
    fig.suptitle(f'{label} — 异常检测结果', fontsize=13, fontweight='bold')
    plt.tight_layout(rect=[0, 0, 1, 0.97])
    save_fig(fig, os.path.join(FIG_DIR, f'Fig_real_anomaly_{label}.png'))


def task3_fusion(mat, label=''):
    """多传感器融合分析（支持任意传感器数）"""
    print(f"\n  --- 多传感器融合 ({label}) ---")
    n_sensors = mat.shape[1]
    t = np.linspace(0, T, N, endpoint=False)

    # 各传感器异常检测
    detections = []
    for i in range(n_sensors):
        det, _ = sliding_window_zscore(mat[:, i], window_size=50)
        detections.append(det)

    # 融合方法
    fused_avg = np.mean(mat, axis=1)
    fused_med = np.median(mat, axis=1)
    noise_vars = [np.var(mat[:200, i]) for i in range(n_sensors)]
    inv_vars = [1 / max(v, 1e-10) for v in noise_vars]
    weights = np.array(inv_vars) / sum(inv_vars)
    fused_w = mat @ weights
    fused_rob = robust_fusion_with_outlier_rejection(mat.T, noise_vars)

    # 融合后的异常检测
    det_avg, _ = sliding_window_zscore(fused_avg, window_size=50)

    # 统计输出
    print(f"  参与融合传感器数: {n_sensors}")
    print(f"  权重分配: {np.round(weights, 4)}")
    print(f"\n  {'信号':<20} {'异常点数':<12} {'异常率':<10} {'方差(g2^)':<10}")
    print("  " + "-" * 52)
    for i in range(n_sensors):
        n_anom = np.sum(detections[i])
        print(f"  {'传感器'+str(i+1):<20} {n_anom:<12} {n_anom/N*100:<10.2f} {np.var(mat[:,i]):<10.6f}")
    print(f"  {'平均融合':<20} {np.sum(det_avg):<12} {np.sum(det_avg)/N*100:<10.2f} {np.var(fused_avg):<10.6f}")

    # 方差对比
    avg_var = np.mean([np.var(mat[:, i]) for i in range(n_sensors)])
    print(f"\n  平均方差: {avg_var:.6f}")
    print(f"  融合后方差: {np.var(fused_avg):.6f}")
    print(f"  方差降幅: {(1 - np.var(fused_avg)/avg_var)*100:.1f}% (理论 1/N={1/n_sensors*100:.1f}%)")

    # 画图
    colors = ['#E74C3C', '#3498DB', '#9C27B0', '#2ECC71', '#FF9800', '#00BCD4']
    n_rows = n_sensors + 3
    fig, axes = plt.subplots(n_rows, 1, figsize=(14, 2.2 * n_rows), sharex=True)

    row = 0
    for i in range(n_sensors):
        ax = axes[row]
        ax.plot(t, mat[:, i], color=colors[i % len(colors)], linewidth=0.6)
        anom = detections[i] == 1
        if np.any(anom):
            y_min, y_max = mat[:, i].min(), mat[:, i].max()
            ax.fill_between(t, y_min, y_max, where=anom, color='red', alpha=0.15, label='异常区域')
        ax.set_ylabel(f'S{i+1} (g)')
        ax.set_title(f'传感器{i+1} — Z-score检出: {np.sum(anom)}点 ({np.sum(anom)/N*100:.1f}%)')
        ax.legend(loc='upper right', fontsize=8)
        ax.grid(True, alpha=0.3)
        ax.set_xlim([0, T])
        row += 1

    ax = axes[row]
    ax.plot(t, fused_avg, color='#2ECC71', linewidth=0.7)
    anom_avg = det_avg == 1
    if np.any(anom_avg):
        ax.fill_between(t, fused_avg.min(), fused_avg.max(),
                        where=anom_avg, color='red', alpha=0.15, label='异常区域')
    ax.set_ylabel('加速度 (g)')
    ax.set_title(f'平均融合 — 异常检出: {np.sum(anom_avg)}点 ({np.sum(anom_avg)/N*100:.1f}%)')
    ax.legend(loc='upper right', fontsize=8)
    ax.grid(True, alpha=0.3)
    ax.set_xlim([0, T])
    row += 1

    ax = axes[row]
    ax.plot(t, fused_rob, color='#9B59B6', linewidth=0.7)
    det_rob, _ = sliding_window_zscore(fused_rob, window_size=50)
    anom_rob = det_rob == 1
    if np.any(anom_rob):
        ax.fill_between(t, fused_rob.min(), fused_rob.max(),
                        where=anom_rob, color='red', alpha=0.15, label='异常区域')
    ax.set_ylabel('加速度 (g)')
    ax.set_title(f'稳健融合 — 异常检出: {np.sum(anom_rob)}点 ({np.sum(anom_rob)/N*100:.1f}%)')
    ax.legend(loc='upper right', fontsize=8)
    ax.grid(True, alpha=0.3)
    ax.set_xlim([0, T])
    row += 1

    ax = axes[row]
    for i in range(n_sensors):
        ax.plot(t, mat[:, i], color=colors[i % len(colors)],
                linewidth=0.3, alpha=0.4, label=f'传感器{i+1}')
    ax.plot(t, fused_avg, 'g-', linewidth=0.9, label='平均融合')
    ax.plot(t, fused_rob, 'm-', linewidth=0.9, label='稳健融合')
    ax.plot(t, fused_w, 'orange', linewidth=0.9, label='方差加权')
    ax.set_xlabel('时间 (s)')
    ax.set_ylabel('加速度 (g)')
    ax.set_title('融合结果总对比')
    ax.legend(loc='upper right', fontsize=8, ncol=2)
    ax.grid(True, alpha=0.3)
    ax.set_xlim([0, T])

    fig.suptitle(f'{label} — 多传感器异常检测与融合', fontsize=14, fontweight='bold')
    plt.tight_layout(rect=[0, 0, 1, 0.97])
    save_fig(fig, os.path.join(FIG_DIR, f'Fig_real_fusion_{label}.png'))


def main():
    print("=" * 60)
    print("MEMS 加速度计 — 真实数据实验（三传感器）")
    print(f"采样率: {FS} Hz, 时长: {T} s, 点数: {N}")
    print("=" * 60)

    if MODE == 'single':
        # 单传感器分析：遍历 Normal / Impact / Loose
        for label, path in REAL_FILES.items():
            if not os.path.exists(path):
                print(f"\n[跳过] {label}: {path} 不存在")
                continue
            t, mat = load_scenario(label)
            if mat is None:
                continue
            x = mat[:, 0]  # 取第一个传感器
            print(f"\n{'='*40}")
            print(f"场景: {label} — 传感器 #1")
            print(f"{'='*40}")
            print(f"  均值={np.mean(x):.4f}g  标准差={np.std(x):.4f}g")
            task1_spectrum(x, label)
            # 如果没有 Normal 数据就无法做异常检测
            if label != 'Normal':
                _, norm_mat = load_scenario('Normal')
                if norm_mat is not None:
                    task2_anomaly_detection(norm_mat[:, 0], x, label)
            else:
                print(f"\n  (Normal 作为基线，不做异常检测)")

    else:
        # 融合分析：对每个场景做三传感器融合 + 异常检测
        for label, path in REAL_FILES.items():
            if not os.path.exists(path):
                print(f"\n[跳过] {label}: {path} 不存在")
                continue
            t, mat = load_scenario(label)
            if mat is None or mat.shape[1] < 2:
                print(f"\n[跳过] {label}: 数据列数 ({mat.shape[1]}) < 2")
                continue

            print(f"\n{'='*40}")
            print(f"场景: {label}")
            print(f"{'='*40}")
            print(f"  传感器数: {mat.shape[1]}")
            for i in range(mat.shape[1]):
                print(f"  S{i+1}: 均值={np.mean(mat[:,i]):.4f}g  标准差={np.std(mat[:,i]):.4f}g")

            task3_fusion(mat, label)

    print("\n" + "=" * 60)
    print("全部完成！输出目录:", FIG_DIR)
    print("=" * 60)


if __name__ == '__main__':
    main()
