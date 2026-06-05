"""
MEMS加速度计大作业 — 共享工具模块
提供所有脚本通用的工具函数、配置和绘图设置
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os

# ====== 全局matplotlib设置 ======
plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# ====== 目录设置 ======
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
    return path


# ====== 信号处理工具 ======

def trailing_mean_std(x, window):
    """
    滑动窗口均值与标准差 (O(n) 向量化实现)
    返回 (mean, std)，前 window+1 个位置共享 x[0:window] 的统计量
    """
    n = len(x)
    cumsum = np.cumsum(x)
    cumsum_sq = np.cumsum(x ** 2)

    s = np.empty(n)
    s2 = np.empty(n)

    first_sum = cumsum[window - 1]
    first_sum_sq = cumsum_sq[window - 1]
    s[:window + 1] = first_sum
    s2[:window + 1] = first_sum_sq

    if n > window + 1:
        s[window + 1:] = cumsum[window:-1] - cumsum[:-(window + 1)]
        s2[window + 1:] = cumsum_sq[window:-1] - cumsum_sq[:-(window + 1)]

    mean = s / window
    var = s2 / window - mean ** 2
    std = np.sqrt(np.maximum(var, 0))
    return mean, std


def calc_mse(est, truth):
    return np.mean((est - truth) ** 2)


def calc_far_mdr(detection, ground_truth):
    """计算假警率(False Alarm Rate)和漏检率(Miss Detection Rate)"""
    normal_mask = (ground_truth == 0)
    anomaly_mask = (ground_truth == 1)
    n_normal = np.sum(normal_mask)
    n_anomaly = np.sum(anomaly_mask)
    false_alarms = np.sum((detection == 1) & normal_mask)
    missed = np.sum((detection == 0) & anomaly_mask)
    far = false_alarms / n_normal * 100 if n_normal > 0 else 0
    mdr = missed / n_anomaly * 100 if n_anomaly > 0 else 0
    return far, mdr


def quick_snr(signal_power, noise_std):
    """计算信噪比(dB)"""
    return 10 * np.log10(signal_power / noise_std ** 2)


def print_table(header, rows, sep="="):
    """格式化打印表格"""
    print(sep * 60)
    print(header)
    print(sep * 60)
    for row in rows:
        print(row)


def save_fig(fig, path, dpi=200):
    """保存图片并自动创建目录"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=dpi, bbox_inches='tight')
    print(f"[OK] 图片已保存: {path}")
    plt.close(fig)


# ====== 数据加载工具（用于真实数据实验） ======

def load_csv_trim(path, n_expected, label="数据"):
    """加载单列CSV数据，不足补零，超出截断"""
    if not os.path.exists(path):
        raise FileNotFoundError(f"未找到 {path}")
    data = np.loadtxt(path, delimiter=',', skiprows=1)
    if len(data) > n_expected:
        data = data[:n_expected]
    elif len(data) < n_expected:
        print(f"[警告] {label} 数据仅 {len(data)} 点，不足 {n_expected} 点，末尾补零。")
        data = np.pad(data, (0, n_expected - len(data)), mode='constant')
    return data


# ====== 异常检测算法 ======
# ── 原始方法（滑动窗口，可能被异常污染） ──

def sliding_window_zscore(signal, window_size=50, threshold=3.0):
    """滑动窗口Z-score检测 — O(n) 向量化实现（窗口含当前点，异常可能被污染）"""
    win_mean, win_std = trailing_mean_std(signal, window_size)
    z_scores = np.where(win_std > 1e-10, np.abs((signal - win_mean) / win_std), 0.0)
    detection = (z_scores > threshold).astype(int)
    return detection, z_scores


def sliding_window_variance_detection(signal, window_size=50, threshold_factor=2.5):
    """滑动窗口方差检测 — O(n) 向量化实现（窗口含当前点）"""
    normal_vars = []
    for k in range(5):
        start = k * window_size
        end = start + window_size
        if end < len(signal):
            normal_vars.append(np.var(signal[start:end]))
    normal_var = np.mean(normal_vars)

    _, win_std = trailing_mean_std(signal, window_size)
    window_vars = win_std ** 2
    detection = (window_vars > threshold_factor * normal_var).astype(int)
    return detection, window_vars


def fixed_threshold_detection(signal, low_percentile=1, high_percentile=99):
    """固定阈值检测 — 基于百分位数设定上下限（已使用固定基线）"""
    low_th = np.percentile(signal[:200], low_percentile)
    high_th = np.percentile(signal[:200], high_percentile)
    detection = ((signal < low_th) | (signal > high_th)).astype(int)
    return detection, (low_th, high_th)


def differential_threshold_detection(signal, threshold_factor=4.0):
    """差分阈值检测 — 对冲击/突变异常非常敏感"""
    diff_signal = np.diff(signal)
    baseline_diff = diff_signal[:200]
    mu_diff = np.mean(baseline_diff)
    sigma_diff = np.std(baseline_diff)
    threshold = threshold_factor * sigma_diff
    diff_values = np.concatenate([[0], np.abs(diff_signal - mu_diff)])
    anomaly = diff_values > threshold
    detection = np.zeros(len(signal), dtype=int)
    detection[anomaly] = 1
    prev_anomaly = np.roll(anomaly, 1)
    prev_anomaly[0] = False
    detection[prev_anomaly] = 1
    return detection, diff_values


# ── 改进方法（固定基线，防止异常污染） ──

def baseline_zscore(signal, baseline_win=200, threshold=3.0):
    """
    固定基线Z-score检测（改进版）
    用前 baseline_win 个正常点估计 μ 和 σ，对整个信号计算 Z-score。
    优点：异常点不会污染基线统计量，大幅脉冲能清晰检出。
    """
    baseline = signal[:baseline_win]
    mu = np.mean(baseline)
    sigma = np.std(baseline)
    if sigma < 1e-10:
        sigma = 1e-10
    z_scores = np.abs(signal - mu) / sigma
    detection = (z_scores > threshold).astype(int)
    return detection, z_scores


def baseline_variance_detection(signal, baseline_win=200, window=50, threshold_factor=4.0):
    """
    固定基线方差比检测（改进版）
    计算滑动窗口方差与基准方差的比值。异常段方差显著增大时触发。
    优点：用固定基线作分母，不会被异常段抬高基线。
    """
    baseline_var = np.var(signal[:baseline_win])
    if baseline_var < 1e-10:
        baseline_var = 1e-10

    # 计算过去向滑动窗口方差（窗口终点 = 当前点）
    n = len(signal)
    window_vars = np.zeros(n)
    cumsum_sq = np.cumsum(signal ** 2)
    cumsum = np.cumsum(signal)
    # 前 window 个点用累积值
    for i in range(min(window, n)):
        window_vars[i] = np.var(signal[:i + 1]) if i > 0 else 0
    if n > window:
        s2 = cumsum_sq[window:] - cumsum_sq[:n - window]
        mean_sums = cumsum[window:] - cumsum[:n - window]
        window_vars[window:] = s2 / window - (mean_sums / window) ** 2

    var_ratio = window_vars / baseline_var
    detection = (var_ratio > threshold_factor).astype(int)
    return detection, var_ratio


def energy_ratio_detection(signal, baseline_win=200, window=50, threshold_factor=3.0):
    """
    能量比检测（新增改进方法）
    计算滑动窗口RMS能量与基线RMS能量的比值。
    对噪声增大类异常特别敏感（比方差检测更稳定）。
    """
    baseline_rms = np.sqrt(np.mean(signal[:baseline_win] ** 2))
    if baseline_rms < 1e-10:
        baseline_rms = 1e-10

    n = len(signal)
    rms = np.zeros(n)
    cumsum_sq = np.cumsum(signal ** 2)
    for i in range(min(window, n)):
        rms[i] = np.sqrt(np.mean(signal[:i + 1] ** 2)) if i > 0 else 0
    if n > window:
        s2 = cumsum_sq[window:] - cumsum_sq[:n - window]
        rms[window:] = np.sqrt(s2 / window)

    energy_ratio = rms / baseline_rms
    detection = (energy_ratio > threshold_factor).astype(int)
    return detection, energy_ratio


def cusum_detection(signal, baseline_win=200, threshold=8.0, drift=0.3):
    """
    CUSUM累积和检测（新增改进方法）
    累积偏离基线的程度，对持续性的微小变化（如漂移、噪声增大）非常敏感。
    参数：
      threshold: 累积和阈值，越大越不敏感
      drift: 允许的微小漂移量，小于此值的波动被忽略
    """
    baseline = signal[:baseline_win]
    mu = np.mean(baseline)

    n = len(signal)
    g_pos = np.zeros(n)  # 正向累积（信号增大）
    g_neg = np.zeros(n)  # 负向累积（信号减小）
    detection = np.zeros(n, dtype=int)

    for t in range(1, n):
        g_pos[t] = max(0, g_pos[t - 1] + (signal[t] - mu) - drift)
        g_neg[t] = max(0, g_neg[t - 1] - (signal[t] - mu) - drift)
        if g_pos[t] > threshold or g_neg[t] > threshold:
            detection[t] = 1
            # 检出后重置
            g_pos[t] = 0
            g_neg[t] = 0

    cusum_values = g_pos + g_neg
    return detection, cusum_values


# ====== 多传感器融合算法 ======

def robust_fusion_with_outlier_rejection(measurements, R_list, threshold=3.0):
    """异常剔除后稳健融合 — 全向量化实现"""
    n_sensors, n_samples = measurements.shape
    base_w = 1.0 / np.array(R_list)

    w_norm = base_w / np.sum(base_w)
    x_ref = measurements.T @ w_norm
    residuals = np.abs(measurements - x_ref)
    mad = np.median(residuals, axis=0) * 1.4826
    mad[mad < 1e-10] = np.sqrt(np.mean(R_list))
    valid_mask = residuals <= threshold * mad

    w_scaled = base_w[:, np.newaxis] * valid_mask
    w_sum = np.sum(w_scaled, axis=0)
    w_sum[w_sum == 0] = 1
    w_normalized = w_scaled / w_sum
    x_fused = np.sum(measurements * w_normalized, axis=0)

    all_rejected = np.sum(valid_mask, axis=0) == 0
    x_fused[all_rejected] = x_ref[all_rejected]

    avg_rejected = n_sensors - np.mean(np.sum(valid_mask, axis=0))
    print(f"\n异常剔除融合：平均每时刻剔除 {avg_rejected:.2f} 个传感器")
    return x_fused


# ====== 改进的融合算法 ======

def kalman_fusion_fast(measurements, R_list, Q=1e-6):
    """
    Kalman滤波融合 — 顺序处理每个传感器
    每个时间步先用随机游走预测，再依次用各传感器测量值更新
    参数:
      measurements: (n_sensors, n_samples) 传感器数据
      R_list: 各传感器噪声方差
      Q: 过程噪声方差（默认1e-6，控制跟踪速度）
    """
    n_sensors, n_samples = measurements.shape
    x_hat = np.zeros(n_samples)
    P = np.zeros(n_samples)

    x_hat[0] = np.mean(measurements[:, 0])
    P[0] = np.mean(R_list)

    for t in range(n_samples):
        if t > 0:
            x_hat[t] = x_hat[t - 1]
            P[t] = P[t - 1] + Q

        for i in range(n_sensors):
            K = P[t] / (P[t] + R_list[i])
            x_hat[t] += K * (measurements[i, t] - x_hat[t])
            P[t] = (1 - K) * P[t]

    return x_hat


def adaptive_weighted_fusion(measurements, window=50):
    """
    自适应加权融合 — 滑动窗口估计局部噪声方差，动态调整权重
    传感器在局部窗口内噪声增大时自动降权
    全向量化实现 O(n_sensors * n_samples)
    """
    n_sensors, n_samples = measurements.shape
    weights = np.zeros((n_sensors, n_samples))

    for i in range(n_sensors):
        _, local_std = trailing_mean_std(measurements[i], window)
        local_var = np.maximum(local_std ** 2, 1e-10)
        weights[i] = 1.0 / local_var

    w_sum = np.sum(weights, axis=0)
    w_sum[w_sum == 0] = 1
    weights /= w_sum

    return np.sum(measurements * weights, axis=0)


def covariance_optimal_fusion(measurements):
    """
    协方差最优融合 — 最小化融合方差理论最优解
    利用基线段样本协方差矩阵计算最优权重 w = (1^T Σ^{-1} 1)^{-1} Σ^{-1} 1
    """
    n_sensors, n_samples = measurements.shape
    init = measurements[:, :min(200, n_samples)]
    Cov = np.cov(init)

    ones = np.ones(n_sensors)
    try:
        inv_Cov = np.linalg.inv(Cov)
        w = inv_Cov @ ones / (ones @ inv_Cov @ ones)
    except np.linalg.LinAlgError:
        w = np.ones(n_sensors) / n_sensors

    print(f"  协方差最优融合权重: {np.round(w, 4)}")
    return measurements.T @ w


# ====== 专业图表样式设置 ======

def set_plot_style():
    """统一设置专业图表样式"""
    plt.rcParams.update({
        'figure.dpi': 150,
        'savefig.dpi': 200,
        'savefig.bbox': 'tight',
        'font.size': 11,
        'axes.titlesize': 13,
        'axes.labelsize': 11,
        'axes.grid': True,
        'axes.axisbelow': True,
        'grid.alpha': 0.25,
        'grid.linestyle': '--',
        'legend.fontsize': 9,
        'legend.framealpha': 0.85,
        'xtick.labelsize': 10,
        'ytick.labelsize': 10,
        'lines.linewidth': 0.8,
        'figure.figsize': (12, 6),
        'figure.facecolor': 'white',
        'axes.facecolor': '#FAFAFA',
        'axes.edgecolor': '#CCCCCC',
        'axes.spines.top': False,
        'axes.spines.right': False,
    })
