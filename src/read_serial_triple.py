"""
=====================================================================
三传感器串口数据采集脚本 — 读取 Arduino + 3×MPU6050 (via TCA9548A)
课程：智能传感与信号处理 (SDM273)
功能：读取3路加速度计数据，保存为CSV
运行方式：python read_serial_triple.py
接线要求：Arduino运行 triple_mpu6050 固件，输出 ax1,ax2,ax3 逗号分隔
=====================================================================
"""

import serial
import numpy as np
import time
import os

# ==================== 用户配置区 ====================
PORT = 'COM8'         # 根据设备管理器修改
# PORT = '/dev/ttyUSB0'  # Linux/Mac
BAUD = 115200
FS = 500
T = 5
N = FS * T
# ===================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
G_PER_LSB = 1.0 / 16384.0  # MPU6050 ±2g 量程


def read_triple(ser: serial.Serial, n: int):
    """读取三传感器逗号分隔数据，返回 3 列数组"""
    data = []
    for line in ser:
        text = line.decode('utf-8', errors='ignore').strip()
        if text == 'DONE':
            break
        parts = [p.strip() for p in text.split(',')]
        try:
            values = [int(p) for p in parts]
            if len(values) >= 3:
                data.append(values[:3])
        except ValueError:
            continue
    arr = np.array(data, dtype=float)
    return arr[:n, 0], arr[:n, 1], arr[:n, 2]


def main():
    print(f"打开串口 {PORT} @ {BAUD} bps ...")
    try:
        ser = serial.Serial(PORT, BAUD, timeout=10)
    except serial.SerialException as e:
        print(f"[错误] {e}")
        print("请检查设备管理器中的 COM 口号。")
        return

    time.sleep(2)
    ser.reset_input_buffer()

    print(f"发送采集指令 S，采集 {N} 点 ({FS}Hz × {T}s)...")
    ser.write(b'S')

    raw1, raw2, raw3 = read_triple(ser, N)

    if len(raw1) == 0:
        print("[错误] 未收到有效数据")
        ser.close()
        return

    # LSB → g 单位
    d1 = raw1 * G_PER_LSB
    d2 = raw2 * G_PER_LSB
    d3 = raw3 * G_PER_LSB

    out_path = os.path.join(BASE_DIR, 'real_accel_triple_loose.csv')
    np.savetxt(out_path, np.column_stack([d1, d2, d3]),
               delimiter=',', header='sensor1_g,sensor2_g,sensor3_g', comments='')
    print(f"[完成] 采集 {len(d1)} 点 × 3 通道")
    print(f"       传感器1: 均值={d1.mean():.4f}g, 标准差={d1.std():.4f}g")
    print(f"       传感器2: 均值={d2.mean():.4f}g, 标准差={d2.std():.4f}g")
    print(f"       传感器3: 均值={d3.mean():.4f}g, 标准差={d3.std():.4f}g")
    print(f"       保存至: {out_path}")

    ser.close()


if __name__ == '__main__':
    main()
