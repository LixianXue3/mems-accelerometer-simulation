"""
=====================================================================
MEMS加速度计振动信号建模、异常检测与多传感器融合
智能传感与信号处理 (SDM273) — 理论课大作业
任务一：传感器信号建模 —— 仿真生成3个加速度计的振动时间序列
任务二：异常检测     —— 添加冲击异常 + 噪声异常，用4种方法检测
任务三：多传感器融合   —— 简单平均 + 加权平均 + 异常剔除后融合 + 中值融合
运行方式：python MEMS_accelerometer_main.py
=====================================================================
"""

import numpy as np
import matplotlib.pyplot as plt
import os

from mems_utils import (
    ensure_dir, trailing_mean_std, calc_mse, calc_far_mdr, quick_snr, print_table,
    sliding_window_zscore, sliding_window_variance_detection,
    fixed_threshold_detection, differential_threshold_detection,
    baseline_zscore, baseline_variance_detection,
    energy_ratio_detection, cusum_detection,
    robust_fusion_with_outlier_rejection, save_fig, set_plot_style,
    kalman_fusion_fast, adaptive_weighted_fusion, covariance_optimal_fusion,
)

set_plot_style()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = ensure_dir(os.path.join(BASE_DIR, 'figures'))
DATA_DIR = ensure_dir(os.path.join(BASE_DIR, 'data'))


# ====================================================================
# 任务一：传感器信号建模
# ====================================================================
print("=" * 60)
print("任务一：传感器信号建模")
print("=" * 60)

fs = 1000
T = 5
N = fs * T
t = np.linspace(0, T, N, endpoint=False)

# 真实物理量：旋转机械振动信号，基频 + 谐波
f1, f2 = 50, 150
A1, A2 = 2.0, 0.8
x_true = A1 * np.sin(2 * np.pi * f1 * t) + A2 * np.sin(2 * np.pi * f2 * t)

# 3个加速度计参数（不同精度等级）
sensor_params = [
    {'bias': 0.05, 'noise_std': 0.15, 'label': '加速度计 #1 (高精度)'},
    {'bias': 0.12, 'noise_std': 0.30, 'label': '加速度计 #2 (中等精度)'},
    {'bias': -0.08, 'noise_std': 0.50, 'label': '加速度计 #3 (低精度)'},
]

np.random.seed(42)
y_clean_list = []
for i, p in enumerate(sensor_params):
    noise = p['noise_std'] * np.random.randn(N)
    y_clean_list.append(x_true + p['bias'] + noise)

# 保存干净数据
np.savetxt(os.path.join(DATA_DIR, 'x_true.csv'), x_true, delimiter=',', header='x_true', comments='')
for i in range(3):
    np.savetxt(os.path.join(DATA_DIR, f'y_clean_sensor{i+1}.csv'), y_clean_list[i],
               delimiter=',', header=f'y_clean_sensor{i+1}', comments='')

# 画图：3个加速度计的时域波形
fig, axes = plt.subplots(4, 1, figsize=(14, 10), sharex=True)
fig.patch.set_facecolor('white')

axes[0].plot(t, x_true, 'k-', linewidth=1.2, label='真实振动信号 x(t)')
axes[0].set_ylabel('振幅', fontweight='bold')
axes[0].set_title('真实物理量（旋转机械振动信号：50Hz + 150Hz）', fontweight='bold')
axes[0].legend(loc='upper right', fontsize=10, framealpha=0.9)
axes[0].set_xlim([0, T])

colors = ['#1565C0', '#EF6C00', '#9C27B0']
labels = ['高精度 (σ=0.15, SNR=20.1dB)', '中等精度 (σ=0.30, SNR=14.1dB)', '低精度 (σ=0.50, SNR=9.7dB)']
for i in range(3):
    axes[i + 1].plot(t, y_clean_list[i], color=colors[i], linewidth=0.5, alpha=0.85, label=labels[i])
    axes[i + 1].set_ylabel('观测值', fontweight='bold')
    axes[i + 1].legend(loc='upper right', fontsize=9, framealpha=0.9)
    axes[i + 1].set_xlim([0, T])

axes[-1].set_xlabel('时间 (s)', fontweight='bold')
fig.suptitle('图1-1  MEMS加速度计振动信号时域波形（3种精度等级对比）', fontsize=14, fontweight='bold')
plt.tight_layout(rect=[0, 0, 1, 0.97])
save_fig(fig, os.path.join(FIG_DIR, 'Fig1-1_vibration_waveforms.png'))

# 统计特征
signal_power = np.var(x_true)
snr_values = [quick_snr(signal_power, p['noise_std']) for p in sensor_params]

print("\n--- 传感器统计特征 ---")
print(f"{'传感器':<20} {'均值':<10} {'方差':<10} {'信噪比(dB)':<15}")
for i in range(3):
    mean_val = np.mean(y_clean_list[i])
    var_val = np.var(y_clean_list[i])
    print(f"{sensor_params[i]['label']:<20} {mean_val:<10.4f} {var_val:<10.4f} {snr_values[i]:<15.2f}")


# ====================================================================
# 任务二：异常检测
# ====================================================================
print("\n" + "=" * 60)
print("任务二：异常检测")
print("=" * 60)

y = y_clean_list[1].copy()
y_anomaly = y.copy()

# 添加两种异常
impulse_mask = np.zeros(N, dtype=bool)
for start_sec in [1.0, 2.5, 3.8]:
    start_idx = int(start_sec * fs)
    duration = int(0.02 * fs)
    end_idx = min(start_idx + duration, N)
    length = end_idx - start_idx
    impulse_mask[start_idx:end_idx] = True
    tri = 8.0 * (1 - np.abs(np.arange(length) - length // 2) / (length // 2)) if length > 1 else np.array([8.0])
    y_anomaly[start_idx:end_idx] += tri

noise_start = int(3.0 * fs)
noise_end = int(4.2 * fs)
noise_mask = np.zeros(N, dtype=bool)
noise_mask[noise_start:noise_end] = True
y_anomaly[noise_mask] += 3.0 * np.random.randn(np.sum(noise_mask))

true_anomaly = (impulse_mask | noise_mask).astype(int)

np.savetxt(os.path.join(DATA_DIR, 'y_with_anomaly.csv'), y_anomaly, delimiter=',', header='y_with_anomaly', comments='')
np.savetxt(os.path.join(DATA_DIR, 'true_anomaly_labels.csv'), true_anomaly, delimiter=',',
           header='true_anomaly_labels', comments='', fmt='%d')
print("[OK] 异常数据已保存")

# 执行6种检测方法（原始方法+改进方法）
detect_bz, bz_scores = baseline_zscore(y_anomaly)
detect_bv, var_ratio = baseline_variance_detection(y_anomaly)
detect_er, energy_ratio = energy_ratio_detection(y_anomaly)
detect_cu, cusum_values = cusum_detection(y_anomaly)
detect_diff, diff_values = differential_threshold_detection(y_anomaly)
detect_fixed, (low_th, high_th) = fixed_threshold_detection(y_anomaly)

# 旧方法（仅用于对比表格，不绘制）
detect_z_old, _ = sliding_window_zscore(y_anomaly)
detect_var_old, _ = sliding_window_variance_detection(y_anomaly)

# 性能对比
print("\n" + "=" * 60)
print("异常检测性能对比：原始 vs 改进方法")
print("=" * 60)

print("\n┌─ 原始方法（异常被自身掩蔽）" + "─" * 29 + "┐")
print(f"│ {'检测方法':<30} {'FAR%':<10} {'MDR%':<10} {'正确率%':<10} │")
print("├" + "─" * 62 + "┤")
for name, det in [
    ('滑动窗口Z-score', detect_z_old),
    ('滑动窗口方差', detect_var_old),
]:
    far, mdr = calc_far_mdr(det, true_anomaly)
    print(f"│ {name:<30} {far:<10.2f} {mdr:<10.2f} {100-mdr:<10.2f} │")
print("├─ 改进/新增方法 " + "─" * 42 + "┤")
print(f"│ {'检测方法':<30} {'FAR%':<10} {'MDR%':<10} {'正确率%':<10} │")
print("├" + "─" * 62 + "┤")
for name, det in [
    ('基线Z-score (改进)', detect_bz),
    ('基线方差比 (改进)', detect_bv),
    ('能量比检测 (新增)', detect_er),
    ('CUSUM累积和 (新增)', detect_cu),
    ('差分阈值', detect_diff),
    ('固定阈值', detect_fixed),
]:
    far, mdr = calc_far_mdr(det, true_anomaly)
    print(f"│ {name:<30} {far:<10.2f} {mdr:<10.2f} {100-mdr:<10.2f} │")
print("└" + "─" * 62 + "┘")

# 画图：异常检测结果对比（8个子图展示全部6种方法）
fig, axes = plt.subplots(8, 1, figsize=(14, 22), sharex=True)
fig.patch.set_facecolor('white')

axes[0].plot(t, y, '#1565C0', linewidth=0.7)
axes[0].set_ylabel('振幅', fontweight='bold')
axes[0].set_title('(a) 原始正常信号（加速度计 #2）', fontweight='bold')
axes[0].set_xlim([0, T])

axes[1].plot(t, y_anomaly, '#C62828', linewidth=0.5)
axes[1].fill_between(t, -6, 6, where=(true_anomaly == 1), color='#E53935', alpha=0.15, label='真实异常区域')
axes[1].set_ylabel('振幅', fontweight='bold')
axes[1].set_title('(b) 添加异常后的信号（红色背景 = 异常区域）', fontweight='bold')
axes[1].legend(loc='upper right', fontsize=9)
axes[1].set_ylim([-6, 6])

# (c) 基线Z-score（改进）
bz_plot = bz_scores.copy()
bz_plot[bz_plot > 8] = 8
axes[2].plot(t, bz_plot, '#7B1FA2', linewidth=0.6, label='Baseline Z-score')
axes[2].axhline(y=3.0, color='#616161', linestyle='--', linewidth=1, label='阈值 = 3.0')
detected_idx_bz = np.where(detect_bz == 1)[0]
axes[2].scatter(t[detected_idx_bz], bz_plot[detected_idx_bz], s=10, color='#D32F2F', alpha=0.5, label='检出异常')
axes[2].set_ylabel('Z-score', fontweight='bold')
axes[2].set_title('(c) 基线Z-score检测结果（改进：固定基线防止污染）', fontweight='bold')
axes[2].legend(loc='upper right', fontsize=9)

# (d) 基线方差比（改进）
axes[3].plot(t, var_ratio, '#E65100', linewidth=0.7, label='方差比')
axes[3].axhline(y=4.0, color='#616161', linestyle='--', linewidth=1, label='阈值 = 4.0')
detected_idx_bv = np.where(detect_bv == 1)[0]
axes[3].scatter(t[detected_idx_bv], var_ratio[detected_idx_bv], s=10, color='#D32F2F', alpha=0.5, label='检出异常')
axes[3].set_ylabel('方差比', fontweight='bold')
axes[3].set_title('(d) 基线方差比检测结果（改进：固定基线分母）', fontweight='bold')
axes[3].legend(loc='upper right', fontsize=9)

# (e) 能量比（新增）
axes[4].plot(t, energy_ratio, '#00695C', linewidth=0.7, label='能量比')
axes[4].axhline(y=3.0, color='#616161', linestyle='--', linewidth=1, label='阈值 = 3.0')
detected_idx_er = np.where(detect_er == 1)[0]
axes[4].scatter(t[detected_idx_er], energy_ratio[detected_idx_er], s=10, color='#D32F2F', alpha=0.5, label='检出异常')
axes[4].set_ylabel('能量比', fontweight='bold')
axes[4].set_title('(e) 能量比检测结果（新增：RMS比值法，对噪声异常敏感）', fontweight='bold')
axes[4].legend(loc='upper right', fontsize=9)

# (f) CUSUM（新增）
axes[5].plot(t, cusum_values, '#E64A19', linewidth=0.6, label='CUSUM')
axes[5].axhline(y=8.0, color='#616161', linestyle='--', linewidth=1, label='阈值 = 8.0')
detected_idx_cu = np.where(detect_cu == 1)[0]
axes[5].scatter(t[detected_idx_cu], cusum_values[detected_idx_cu], s=10, color='#D32F2F', alpha=0.5, label='检出异常')
axes[5].set_ylabel('CUSUM', fontweight='bold')
axes[5].set_title('(f) CUSUM累积和检测结果（新增：对持续性微小变化敏感）', fontweight='bold')
axes[5].legend(loc='upper right', fontsize=9)

# (g) 差分阈值
diff_th = 4.0 * np.std(diff_values[1:201])
axes[6].plot(t, diff_values, '#4E342E', linewidth=0.5, label='差分绝对值')
axes[6].axhline(y=diff_th, color='#616161', linestyle='--', linewidth=1, label=f'阈值 = {diff_th:.3f}')
detected_idx_diff = np.where(detect_diff == 1)[0]
axes[6].scatter(t[detected_idx_diff], diff_values[detected_idx_diff], s=10, color='#D32F2F', alpha=0.5, label='检出异常')
axes[6].set_ylabel('差分幅值', fontweight='bold')
axes[6].set_title('(g) 差分阈值检测结果', fontweight='bold')
axes[6].legend(loc='upper right', fontsize=9)

# (h) 固定阈值
axes[7].plot(t, y_anomaly, '#1565C0', linewidth=0.5, label='异常信号')
axes[7].axhline(y=high_th, color='#616161', linestyle='--', linewidth=0.8, label=f'上阈值 = {high_th:.2f}')
axes[7].axhline(y=low_th, color='#616161', linestyle='--', linewidth=0.8, label=f'下阈值 = {low_th:.2f}')
detected_idx_fixed = np.where(detect_fixed == 1)[0]
axes[7].scatter(t[detected_idx_fixed], y_anomaly[detected_idx_fixed], s=10, color='#D32F2F', alpha=0.5, label='检出异常')
axes[7].set_ylabel('振幅', fontweight='bold')
axes[7].set_title('(h) 固定阈值检测结果', fontweight='bold')
axes[7].legend(loc='upper right', fontsize=9)

axes[-1].set_xlabel('时间 (s)', fontweight='bold')
fig.suptitle('图2-1  优化后异常检测结果对比：6种方法在冲击+噪声异常上的表现', fontsize=14, fontweight='bold')
plt.tight_layout(rect=[0, 0, 1, 0.97])
save_fig(fig, os.path.join(FIG_DIR, 'Fig2-1_anomaly_detection_results.png'))

# 参数敏感性分析（使用改进的基线Z-score）
print("\n--- 参数敏感性分析：基线长度对基线Z-score检测的影响 ---")
print(f"{'基线长度':<12} {'假警率(FAR%)':<15} {'漏检率(MDR%)':<15}")
for b_win in [50, 100, 200, 500]:
    det_w, _ = baseline_zscore(y_anomaly, baseline_win=b_win, threshold=3.0)
    far_w, mdr_w = calc_far_mdr(det_w, true_anomaly)
    print(f"{b_win:<12} {far_w:<15.2f} {mdr_w:<15.2f}")

print("\n--- 参数敏感性分析：基线Z-score阈值的影响 ---")
print(f"{'阈值':<12} {'假警率(FAR%)':<15} {'漏检率(MDR%)':<15}")
for th in [2.0, 2.5, 3.0, 3.5, 4.0]:
    det_th, _ = baseline_zscore(y_anomaly, baseline_win=200, threshold=th)
    far_th, mdr_th = calc_far_mdr(det_th, true_anomaly)
    print(f"{th:<12} {far_th:<15.2f} {mdr_th:<15.2f}")


# ====================================================================
# 任务三：多传感器融合
# ====================================================================
print("\n" + "=" * 60)
print("任务三：多传感器融合")
print("=" * 60)

y_signals = np.array(y_clean_list)

# 方法1：简单平均
fusion_avg = np.mean(y_signals, axis=0)

# 方法2：加权平均融合（基于信噪比加权）
snr_linear = signal_power / np.array([p['noise_std'] ** 2 for p in sensor_params])
weights = snr_linear / np.sum(snr_linear)
fusion_weighted = y_signals.T @ weights

print(f"\n基于信噪比的权重分配：")
for i in range(3):
    print(f"  {sensor_params[i]['label']}: w = {weights[i]:.4f}")

# 方法3：异常剔除后融合
fusion_robust = robust_fusion_with_outlier_rejection(
    y_signals, [p['noise_std'] ** 2 for p in sensor_params]
)

# 方法4：中值融合
fusion_median = np.median(y_signals, axis=0)

# ── 新增改进融合方法 ──
print("\n--- 新增融合方法 ---")

# 方法5：Kalman滤波融合
noise_vars = [p['noise_std'] ** 2 for p in sensor_params]
fusion_kalman = kalman_fusion_fast(y_signals, noise_vars, Q=0.5)
print(f"  Kalman滤波融合完成")

# 方法6：自适应加权融合
fusion_adaptive = adaptive_weighted_fusion(y_signals, window=50)
print(f"  自适应加权融合完成")

# 方法7：协方差最优融合
fusion_cov = covariance_optimal_fusion(y_signals)

# MSE对比（全部7种方法）
mse_results = {
    '简单平均融合': calc_mse(fusion_avg, x_true),
    '加权平均融合 (SNR加权)': calc_mse(fusion_weighted, x_true),
    '异常剔除+稳健融合': calc_mse(fusion_robust, x_true),
    '中值融合': calc_mse(fusion_median, x_true),
    'Kalman滤波融合 (新增)': calc_mse(fusion_kalman, x_true),
    '自适应加权融合 (新增)': calc_mse(fusion_adaptive, x_true),
    '协方差最优融合 (新增)': calc_mse(fusion_cov, x_true),
}

# 找到最优方法
best_method = min(mse_results, key=mse_results.get)

print("\n" + "=" * 60)
print("多传感器融合MSE对比（全部7种方法）")
print("=" * 60)
print(f"\n{'方法':<30} {'MSE':<12} {'RMSE':<12}")
for i in range(3):
    mse_single = calc_mse(y_signals[i], x_true)
    print(f"{'  ' + sensor_params[i]['label']:<30} {mse_single:<12.4f} {np.sqrt(mse_single):<12.4f}")
print("-" * 54)
for name, mse in mse_results.items():
    marker = ' *' if name == best_method else ''
    print(f"{name:<30} {mse:<12.4f} {np.sqrt(mse):<12.4f}{marker}")
print(f"\n* 最优方法: {best_method} (MSE = {mse_results[best_method]:.4f})")

# 画图：融合效果对比
colors_mat = ['#1565C0', '#EF6C00', '#9C27B0']
bar_colors = ['#2E7D32', '#1565C0', '#6A1B9A', '#E65100', '#00838F', '#F57C00', '#AD1457']

fig, axes = plt.subplots(2, 1, figsize=(14, 8))
fig.patch.set_facecolor('white')

t_zoom = t[:1000]
x_zoom = x_true[:1000]
y_zoom = y_signals[:, :1000]

best_method_name = min(mse_results, key=mse_results.get)
best_fusion_map = {
    '简单平均融合': fusion_avg,
    '加权平均融合 (SNR加权)': fusion_weighted,
    '异常剔除+稳健融合': fusion_robust,
    '中值融合': fusion_median,
    'Kalman滤波融合 (新增)': fusion_kalman,
    '自适应加权融合 (新增)': fusion_adaptive,
    '协方差最优融合 (新增)': fusion_cov,
}
fusion_best = best_fusion_map[best_method_name]

axes[0].plot(t_zoom, x_zoom, 'k-', linewidth=1.8, label='真实信号 x(t)')
for i in range(3):
    mse_s = calc_mse(y_signals[i], x_true)
    axes[0].plot(t_zoom, y_zoom[i], color=colors_mat[i], linewidth=0.35, alpha=0.5,
                 label=f'传感器 #{i+1} (MSE={mse_s:.3f})')
axes[0].plot(t_zoom, fusion_best[:1000], '#2E7D32', linewidth=1.8,
             label=f'{best_method_name} (MSE={mse_results[best_method_name]:.4f})')
axes[0].set_ylabel('振幅', fontweight='bold')
axes[0].set_title('(a) 融合前后信号对比（前1秒放大视图）', fontweight='bold')
axes[0].legend(loc='upper right', ncol=2, fontsize=8, framealpha=0.9)

methods_names = list(mse_results.keys())
mse_values = list(mse_results.values())
bars = axes[1].bar(methods_names, mse_values, color=bar_colors, width=0.55, edgecolor='white', linewidth=0.5)
for bar, val in zip(bars, mse_values):
    axes[1].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.002,
                 f'{val:.4f}', ha='center', va='bottom', fontsize=9, fontweight='bold')
for i in range(3):
    mse_single = calc_mse(y_signals[i], x_true)
    ls = '-' if i == 0 else ('--' if i == 1 else ':')
    axes[1].axhline(y=mse_single, color=colors_mat[i], linestyle=ls, linewidth=1.2,
                    label=f'传感器 #{i+1} (MSE={mse_single:.3f})')
axes[1].set_ylabel('MSE（均方误差）', fontweight='bold')
axes[1].set_title('(b) 不同融合方法的MSE对比（越低越好）', fontweight='bold')
axes[1].set_xticks(range(len(methods_names)))
axes[1].set_xticklabels(['简单平均', 'SNR加权', '稳健融合', '中值融合',
                          'Kalman', '自适应', '协方差最优'], fontsize=9)
axes[1].legend(loc='upper right', fontsize=8, framealpha=0.9)

fig.suptitle(f'图3-1  多传感器融合效果对比：{best_method_name}最优 (MSE={mse_results[best_method_name]:.4f})',
             fontsize=14, fontweight='bold')
plt.tight_layout(rect=[0, 0, 1, 0.96])
save_fig(fig, os.path.join(FIG_DIR, 'Fig3-1_fusion_comparison.png'))

# 补充分析：异常传感器对融合的影响
print("\n" + "=" * 60)
print("补充分析：异常传感器对融合的影响")
print("=" * 60)

y_corrupted = y_signals.copy()
corrupt_start = int(2.0 * fs)
y_corrupted[1, corrupt_start:] += 3.0  # 传感器#2注入偏移（其他2个正常，检验稳健融合的抗干扰能力）

avg_corrupted = np.mean(y_corrupted, axis=0)
weighted_corrupted = y_corrupted.T @ weights
robust_corrupted = robust_fusion_with_outlier_rejection(
    y_corrupted, [p['noise_std'] ** 2 for p in sensor_params]
)
median_corrupted = np.median(y_corrupted, axis=0)
kalman_corrupted = kalman_fusion_fast(y_corrupted, noise_vars, Q=0.5)
adaptive_corrupted = adaptive_weighted_fusion(y_corrupted, window=50)
cov_corrupted = covariance_optimal_fusion(y_corrupted)

normal_list = [mse_results['简单平均融合'], mse_results['加权平均融合 (SNR加权)'],
               mse_results['异常剔除+稳健融合'], mse_results['中值融合'],
               mse_results['Kalman滤波融合 (新增)'], mse_results['自适应加权融合 (新增)'],
               mse_results['协方差最优融合 (新增)']]
corrupt_list = [calc_mse(avg_corrupted, x_true), calc_mse(weighted_corrupted, x_true),
                calc_mse(robust_corrupted, x_true), calc_mse(median_corrupted, x_true),
                calc_mse(kalman_corrupted, x_true), calc_mse(adaptive_corrupted, x_true),
                calc_mse(cov_corrupted, x_true)]
method_names_list = ['简单平均', 'SNR加权', '稳健融合', '中值融合',
                     'Kalman滤波', '自适应加权', '协方差最优']

print(f"\n{'方法':<20} {'正常MSE':<12} {'异常MSE':<12} {'退化幅度':<12}")
print("-" * 56)
for name, n, c in zip(method_names_list, normal_list, corrupt_list):
    degrade = (c / n - 1) * 100
    print(f"{name:<20} {n:<12.4f} {c:<12.4f} {degrade:<+11.2f}%")

# 保存实验结果汇总
summary_path = os.path.join(BASE_DIR, '实验结果汇总.txt')
with open(summary_path, 'w', encoding='utf-8') as f:
    f.write("===============================================\n")
    f.write("MEMS加速度计大作业 — 实验结果汇总\n")
    f.write("智能传感与信号处理 (SDM273)\n")
    f.write("===============================================\n\n")
    f.write("【任务一】传感器建模\n")
    f.write(f"采样频率: {fs} Hz, 仿真时长: {T} s, 采样点数: {N}\n")
    f.write(f"真实信号: x(t) = {A1}·sin(2π·{f1}·t) + {A2}·sin(2π·{f2}·t)\n\n")
    f.write(f"{'传感器':<20} {'偏差':<10} {'噪声标准差':<12} {'信噪比(dB)':<15}\n")
    for i, p in enumerate(sensor_params):
        f.write(f"{p['label']:<20} {p['bias']:<+10.3f} {p['noise_std']:<12.3f} {snr_values[i]:<15.2f}\n")
    f.write("\n【任务二】异常检测\n")
    f.write(f"添加异常: 冲击异常(3处×20ms) + 噪声异常(3.0~4.2s)\n")
    f.write(f"检测方法(原始): 滑动窗口Z-score / 滑动窗口方差\n")
    f.write(f"检测方法(改进): 基线Z-score / 基线方差比 / 能量比 / CUSUM / 差分阈值 / 固定阈值\n\n")
    f.write(f"{'检测方法':<30} {'FAR%':<10} {'MDR%':<10}\n")
    for name, det in [('滑动窗口Z-score(原始)', detect_z_old),
                       ('滑动窗口方差(原始)', detect_var_old),
                       ('基线Z-score(改进)', detect_bz),
                       ('基线方差比(改进)', detect_bv),
                       ('能量比(新增)', detect_er),
                       ('CUSUM(新增)', detect_cu),
                       ('差分阈值', detect_diff),
                       ('固定阈值', detect_fixed)]:
        far, mdr = calc_far_mdr(det, true_anomaly)
        f.write(f"{name:<30} {far:<10.2f} {mdr:<10.2f}\n")

    f.write("\n【任务三】多传感器融合\n")
    f.write(f"融合方法: 简单平均 / SNR加权(w={np.round(weights, 4).tolist()}) / ")
    f.write(f"稳健融合 / 中值融合 / Kalman滤波 / 自适应加权 / 协方差最优\n\n")
    f.write(f"{'方法':<30} {'MSE':<12}\n")
    for i in range(3):
        f.write(f"{sensor_params[i]['label']:<30} {calc_mse(y_signals[i], x_true):<12.4f}\n")
    f.write("-" * 42 + "\n")
    for name, mse in mse_results.items():
        f.write(f"{name:<30} {mse:<12.4f}\n")

print(f"\n[OK] 实验结果汇总已保存: 实验结果汇总.txt")
print("\n" + "=" * 60)
print("全部任务完成！")
print(f"图片保存在: {FIG_DIR}")
print(f"数据保存在: {DATA_DIR}")
print("=" * 60)
