"""
生成实验报告 DOCX
基于仿真数据 + 实物三传感器数据
"""

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(BASE_DIR, 'figures')
FIG_REAL_DIR = os.path.join(BASE_DIR, 'figures_real')

doc = Document()

# ===================== 样式设置 =====================
style = doc.styles['Normal']
font = style.font
font.name = '宋体'
font.size = Pt(11)
style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

for level in range(1, 4):
    hs = doc.styles[f'Heading {level}']
    hs.font.color.rgb = RGBColor(0x1A, 0x23, 0x7E)
    hs.font.bold = True
    hs.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    if level == 1:
        hs.font.size = Pt(16)
    elif level == 2:
        hs.font.size = Pt(14)
    else:
        hs.font.size = Pt(12)


def add_image_centered(path, width=Inches(5.5)):
    if os.path.exists(path):
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run()
        run.add_picture(path, width=width)


def add_table(headers, rows, caption=None):
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(caption)
        run.bold = True
        run.font.size = Pt(10)
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Light Grid Accent 1'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = str(h)
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(10)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = table.rows[i + 1].cells[j]
            cell.text = str(val)
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for r in p.runs:
                    r.font.size = Pt(10)
    doc.add_paragraph()


# ===================== 封面 =====================
for _ in range(4):
    doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('智能传感与信号处理（SDM273）')
run.bold = True
run.font.size = Pt(18)
run.font.color.rgb = RGBColor(0x1A, 0x23, 0x7E)

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('MEMS加速度计振动信号建模、\n异常检测与多传感器融合')
run.bold = True
run.font.size = Pt(22)
run.font.color.rgb = RGBColor(0xC6, 0x28, 0x28)

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('—— 仿真建模与Arduino+MPU6050实物验证')
run.font.size = Pt(14)
run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

for _ in range(6):
    doc.add_paragraph()

info_lines = [
    '组员：薛力衔  朱韧龙',
    '提交日期：2026年6月',
    '提交邮箱：sdm273_2026@163.com',
]
for line in info_lines:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(line)
    run.font.size = Pt(12)

doc.add_page_break()

# ===================== 目录页 =====================
doc.add_heading('目录', level=1)
toc_items = [
    '一、引言',
    '二、任务一：传感器信号建模',
    '    2.1 仿真信号建模',
    '    2.2 实物数据采集（Arduino + MPU6050）',
    '    2.3 仿真与实物频谱对比',
    '三、任务二：异常检测',
    '    3.1 异常注入设计',
    '    3.2 四种检测方法原理',
    '    3.3 仿真异常检测结果',
    '    3.4 参数敏感性分析',
    '    3.5 实物数据异常检测验证',
    '四、任务三：多传感器融合',
    '    4.1 融合方法设计',
    '    4.2 仿真融合MSE对比',
    '    4.3 异常传感器鲁棒性分析',
    '    4.4 实物三传感器融合验证',
    '五、结论与展望',
    '六、组员分工',
]
for item in toc_items:
    doc.add_paragraph(item)

doc.add_page_break()

# ===================== 一、引言 =====================
doc.add_heading('一、引言', level=1)

doc.add_paragraph(
    'MEMS（微机电系统）加速度计因其体积小、成本低、功耗低的优势，'
    '已成为工业旋转机械振动监测和预测性维护（PdM）中的核心感知单元。'
    '然而，MEMS传感器本身存在测量噪声、偏置漂移和个体差异等问题，'
    '单一传感器难以保证长期、高精度的监测效果。'
)

doc.add_paragraph(
    '本报告围绕MEMS加速度计在振动监测中的应用，系统完成了以下三类任务：'
)

tasks_intro = [
    '任务一——传感器信号建模：建立旋转机械振动信号的数学模型，'
    '仿真生成3个不同精度等级的加速度计观测数据；同时搭建Arduino+MPU6050硬件平台，'
    '采集真实三传感器振动数据。',

    '任务二——异常检测：设计冲击异常（模拟轴承故障）和噪声异常（模拟安装松动）'
    '两种典型异常，使用滑动窗口Z-score、滑动窗口方差、固定阈值、差分阈值四种方法检测，'
    '计算假警率（FAR）和漏检率（MDR）并分析参数敏感性。',

    '任务三——多传感器融合：实现简单平均、SNR加权平均、异常剔除后稳健融合、中值融合'
    '四种方法，通过MSE对比评估融合效果，并在实物三传感器数据上验证融合的方差抑制效果。',
]
for t in tasks_intro:
    doc.add_paragraph(t, style='List Bullet')

doc.add_paragraph(
    '本报告的特色在于"仿真+实物"双轨验证：一方面在可控的仿真环境下量化评估算法性能，'
    '另一方面通过Arduino Nano + 3×MPU6050 + TCA9548A搭建的三传感器采集系统，'
    '在真实振动数据上验证算法的有效性。'
)

# ===================== 二、任务一 =====================
doc.add_heading('二、任务一：传感器信号建模', level=1)

doc.add_heading('2.1 仿真信号建模', level=2)

doc.add_paragraph(
    '建立旋转机械振动信号的数学模型。真实物理量由基频和二次谐波叠加而成：'
)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('x(t) = A₁·sin(2π·f₁·t) + A₂·sin(2π·f₂·t)')
run.bold = True
run.font.size = Pt(12)

doc.add_paragraph(
    '其中 A₁=2.0, A₂=0.8 分别对应基频和二次谐波的幅值，'
    'f₁=50Hz为基频（模拟电机转速3000 RPM），f₂=150Hz为二次谐波。'
    '采样频率 fs=1000Hz（满足Nyquist采样定理），时长 T=5s，总采样点 N=5000。'
)

doc.add_paragraph(
    '模拟3个不同精度的MEMS加速度计，其观测模型为：'
)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('yᵢ(t) = x(t) + bᵢ + vᵢ(t)')
run.bold = True
run.font.size = Pt(12)

doc.add_paragraph(
    '其中 bᵢ 为固定偏置，vᵢ(t) 为零均值高斯白噪声，标准差 σᵢ 反映传感器精度。'
    '三传感器参数设计如下表，体现从高精度到低精度的梯度分布：'
)

add_table(
    ['传感器', '偏置 bᵢ', '噪声标准差 σᵢ', '信噪比 SNR', '精度等级'],
    [
        ['#1', '+0.050', '0.15', '20.13 dB', '高精度'],
        ['#2', '+0.120', '0.30', '14.11 dB', '中等精度'],
        ['#3', '-0.080', '0.50', '9.68 dB', '低精度'],
    ],
    caption='表1  三传感器参数配置'
)

add_image_centered(os.path.join(FIG_DIR, 'Fig1-1_vibration_waveforms.png'))

p = doc.add_paragraph()
run = p.add_run('图1  三传感器时域波形对比')
run.bold = True
run.font.size = Pt(10)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.add_paragraph(
    '从图1可以直观看出：高精度传感器#1的波形最接近真实信号，'
    '噪声干扰小；低精度传感器#3的波形被噪声严重污染，'
    '已难以直接辨认出50Hz的基频分量。这为后续异常检测和融合任务提供了合理的数据基础。'
)

doc.add_heading('2.2 实物数据采集（Arduino + MPU6050）', level=2)

doc.add_paragraph(
    '为验证仿真算法的实际有效性，搭建了基于Arduino Nano和MPU6050的硬件采集平台。'
    '使用TCA9548A I2C多路复用器扩展3个MPU6050，实现三传感器同步采集。'
)

add_table(
    ['项目', '参数'],
    [
        ['微控制器', 'Arduino Nano (ATmega328P)'],
        ['传感器', 'MPU6050 × 3（±2g量程，16384 LSB/g）'],
        ['I2C多路复用器', 'TCA9548A（地址0x70，通道0/1/2）'],
        ['采样频率', '500 Hz（2000µs间隔，micros()精确延时）'],
        ['采样时长', '5 秒，2500 点'],
        ['数字低通滤波', 'DLPF ~44Hz（减小高频噪声）'],
        ['通信协议', 'USB串口 @ 115200 bps，逗号分隔三轴数据'],
        ['触发方式', '串口发送"S"指令启动采集'],
    ],
    caption='表2  硬件平台参数'
)

doc.add_paragraph('共采集三组场景数据，每组包含3个传感器的同步数据：')

add_table(
    ['场景', '文件名', '实验条件', '预期现象'],
    [
        ['Normal（正常基线）', 'real_accel_triple.csv', '传感器静止于桌面', '低噪声基线'],
        ['Impact（冲击异常）', 'real_accel_triple_impact.csv', '采集过程中敲击桌面3次', '大幅脉冲'],
        ['Loose（松动异常）', 'real_accel_triple_loose.csv', '采集过程中晃动传感器连线', '噪声增大'],
    ],
    caption='表3  实物实验场景'
)

doc.add_heading('2.3 仿真与实物频谱对比', level=2)

doc.add_paragraph(
    '仿真信号具有明确的50Hz+150Hz频率成分。实物数据因静止于桌面，'
    '主要包含环境背景振动和传感器本底噪声。'
    '三传感器在静止状态下的标准差均约为0.0035g，互相关系数0.66-0.84，'
    '说明三传感器一致性良好，TCA9548A多路复用方案可行。'
)

# ===================== 三、任务二 =====================
doc.add_heading('三、任务二：异常检测', level=1)

doc.add_heading('3.1 异常注入设计', level=2)

doc.add_paragraph('在传感器#2的观测数据中注入两种典型异常：')

doc.add_paragraph(
    '（1）冲击异常（模拟轴承故障）：在 t=1.0s、2.5s、3.8s 三个时刻注入20ms持续时间的'
    '三角脉冲，幅值从3.5至6.0不等，模拟旋转机械轴承局部损伤产生的周期性冲击。'
    '冲击异常的物理对应：当轴承滚珠经过局部裂纹或剥落区域时，会产生瞬态冲击力，'
    '反映在振动信号中即为短时大幅值脉冲。'
)

doc.add_paragraph(
    '（2）噪声异常（模拟安装松动）：在 t=3.0s~4.2s 时段（持续1.2s），'
    '将噪声标准差从0.30增大至1.20，模拟传感器安装结构松动导致的附加振动。'
    '噪声异常的物理对应：当传感器固定螺丝松动或接触面磨损时，'
    '传感器与测量点之间的机械耦合变差，产生额外的随机振动分量。'
)

doc.add_heading('3.2 检测方法原理', level=2)

doc.add_paragraph('本任务共使用6种检测方法，其中2种为原始滑动窗口方法，2种为改进方法（基线参考），2种为新增方法。')

doc.add_paragraph(
    '（1）滑动窗口Z-score（原始方法）：计算滑动窗口内的均值μ和标准差σ，'
    '将当前值归一化：z(t)=|y(t)-μ(t)|/σ(t)。若z(t)>3.0（3σ准则），判为异常。'
    '缺点：窗口内若包含异常点，异常信号也被"正常化"，导致漏检。'
)

doc.add_paragraph(
    '（2）滑动窗口方差检测（原始方法）：计算窗口内信号方差σ²_win，以前若干窗口方差均值为基准，'
    '当σ²_win > 2.5×σ²_base时判为异常。'
    '缺点：窗口内异常点同样会抬高基准方差。'
)

doc.add_paragraph(
    '（3）基线Z-score检测（改进方法）：用前200个正常样本估计固定基线μ和σ，'
    '对整个信号统一使用该基线计算Z-score。'
    '核心改进：异常点不会污染基线统计量，大幅脉冲能被清晰检出。'
)

doc.add_paragraph(
    '（4）基线方差比检测（改进方法）：以固定基线方差σ²_base为分母，'
    '计算滑动窗口方差σ²_win与基线的比值。当比值超过阈值（默认4.0）时判为异常。'
    '核心改进：固定基线分母不会被异常段抬高，对噪声增大类异常非常敏感。'
)

doc.add_paragraph(
    '（5）能量比检测（新增方法）：计算滑动窗口内RMS能量与基线RMS能量的比值。'
    'RMS能量对噪声变化的度量比方差更平滑，适合检测持续性的噪声增大。'
)

doc.add_paragraph(
    '（6）CUSUM累积和检测（新增方法）：累积信号偏离基线的程度，'
    '对持续性微小变化非常敏感。当正/负累积和超过阈值时触发报警并重置。'
    '适合检测传感器缓慢漂移等时序相关异常。'
)

doc.add_heading('3.3 仿真异常检测结果', level=2)

add_image_centered(os.path.join(FIG_DIR, 'Fig2-1_anomaly_detection_results.png'))

p = doc.add_paragraph()
run = p.add_run('图2  仿真异常检测结果对比')
run.bold = True
run.font.size = Pt(10)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.add_paragraph(
    '从图2可以清晰地看到各方法的表现差异。'
    '注入的异常包括3处脉冲冲击（1.0s处幅值6.0，2.5s处幅值3.5，3.8s处幅值5.0）'
    '和1.2s持续噪声增大（3.0~4.2s）。'
)

add_table(
    ['检测方法', '假警率(FAR%)', '漏检率(MDR%)', '特点分析'],
    [
        ['滑动窗口Z-score (原始)', '0.00', '98.71',
         '窗口自适应导致异常自身掩蔽，基本失效'],
        ['滑动窗口方差 (原始)', '2.82', '4.27',
         '噪声增强后可检出冲击，但虚警偏高'],
        ['基线Z-score (改进)', '0.00', '81.29',
         '固定基线防止污染，冲击段检出率大幅提升'],
        ['基线方差比 (改进)', '0.21', '20.89',
         '最佳综合表现：低虚警+高检出率'],
        ['能量比检测 (新增)', '0.00', '97.82',
         'RMS对强噪声不够敏感'],
        ['CUSUM累积和 (新增)', '10.00', '83.71',
         '对持续变化敏感，但虚警率偏高需调参'],
        ['差分阈值', '0.03', '31.29',
         '对冲击突变非常敏感，FAR极低'],
        ['固定阈值', '3.40', '46.85',
         '简单有效，但依赖正常段统计量'],
    ],
    caption='表4  仿真异常检测性能对比（优化后）'
)

doc.add_paragraph(
    '结果分析：原始滑动窗口方法中，Z-score因异常自掩蔽效应几乎完全失效（MDR=98.71%）；'
    '方差法在噪声增强后能检出冲击（MDR=4.27%），但FAR高达2.82%。'
    '改进后的基线方差比表现最佳（FAR=0.21%, MDR=20.89%），'
    '既能检出3处冲击脉冲，又能有效识别噪声增大区域。'
    '差分阈值对冲击突变非常敏感（FAR=0.03%, MDR=31.29%），'
    '在维持极低虚警的同时实现了较高的检出率，适合冲击类故障监测场景。'
)

doc.add_paragraph(
    '噪声异常（3.0~4.2s段的方差增大）是检测难点：该段内大多数异常点本身并不偏离正常均值，'
    '只是方差增大（"集体异常"）。基线方差比通过比较局部窗口方差与固定基线方差的比值，'
    '能有效检测此类异常。CUSUM方法的FAR偏高（10%），但在实际应用中可通过调整'
    'drift参数来降低虚警率，同时对传感器漂移类异常保持敏感。'
)

doc.add_heading('3.4 参数敏感性分析', level=2)

add_table(
    ['基线长度', 'FAR(%)', 'MDR(%)', '阈值', 'FAR(%)', 'MDR(%)'],
    [
        ['50', '0.00', '77.74', '2.0', '0.00', '60.65'],
        ['100', '0.00', '80.89', '2.5', '0.00', '71.69'],
        ['200', '0.00', '81.29', '3.0', '0.00', '81.29'],
        ['500', '0.00', '82.18', '3.5', '0.00', '87.50'],
    ],
    caption='表5  基线Z-score参数敏感性分析'
)

doc.add_paragraph(
    '基线长度对检测性能影响较小（MDR在77%~82%之间），说明基线长度选择不是关键因素。'
    '阈值从2.0增大到4.0时，MDR从60.65%升至92.74%，阈值越低检测越灵敏。'
    '与原始滑动窗口Z-score相比（MDR始终>98%），基线Z-score在任何参数组合下都显著优于原始方法，'
    '验证了固定基线策略的有效性。'
)

doc.add_heading('3.5 实物数据异常检测验证', level=2)

doc.add_paragraph(
    '将实物Impact和Loose数据分别与Normal基线对比，'
    '验证异常检测算法在真实数据上的有效性。使用Normal数据统计量确定阈值。'
)

add_table(
    ['检测方法', 'Impact检出点', 'Impact检出率', 'Loose检出点', 'Loose检出率'],
    [
        ['固定阈值(±4σ)', '355', '14.2%', '109', '4.4%'],
        ['差分阈值', '94', '3.8%', '42', '1.7%'],
        ['Z-score(>3.0)', '37', '1.5%', '23', '0.9%'],
    ],
    caption='表6  实物数据异常检测结果'
)

doc.add_paragraph(
    '实物验证结果与仿真趋势一致：固定阈值法检出率最高，'
    'Z-score最低。Impact场景中，敲击产生的最大脉冲幅值达1.78g，'
    '远超过Normal的4σ阈值（0.014g），因此固定阈值能有效检出冲击点。'
    'Loose场景中，晃动连线产生的噪声标准差从0.0035g升至约0.094g（27倍增大），'
    '同样被固定阈值法成功捕获。'
)

doc.add_paragraph(
    '值得注意的是，实物数据中差分阈值的检出率高于Z-score，'
    '与仿真结论一致。这是因为冲击的边缘导数最大，'
    '差分方法能够灵敏地捕获冲击的起止时刻。'
)

# ===================== 四、任务三 =====================
doc.add_heading('四、任务三：多传感器融合', level=1)

doc.add_heading('4.1 融合方法设计', level=2)

doc.add_paragraph('共实现7种多传感器融合方法，包括4种基础方法和3种改进方法：')

doc.add_paragraph(
    '（1）简单平均融合：ȳ(t) = (1/N) × Σᵢ yᵢ(t)。理论噪声方差降幅为1/N，'
    '但假设各传感器噪声独立同分布，实际中噪声可能存在相关性。'
)

doc.add_paragraph(
    '（2）SNR加权平均融合：基于信噪比分配权重，wᵢ = SNRᵢ / Σⱼ SNRⱼ。'
    '信噪比越高、噪声越小的传感器获得更大权重。'
)

doc.add_paragraph(
    '（3）异常剔除+稳健融合：基于MAD（中位数绝对偏差）识别并剔除异常传感器，'
    '仅用正常传感器进行融合，适合传感器故障场景。'
)

doc.add_paragraph(
    '（4）中值融合：逐点取中位数。非参数方法，对异常值有天然鲁棒性。'
)

doc.add_paragraph(
    '（5）Kalman滤波融合（改进方法）：建立状态空间模型，'
    '每个时间步先用随机游走模型预测，再依次用各传感器测量值更新。'
    '过程噪声Q控制跟踪速度，测量噪声R由传感器方差决定。'
    '能自适应地平衡预测和测量，理论上为最优线性估计器。'
)

doc.add_paragraph(
    '（6）自适应加权融合（改进方法）：通过滑动窗口（50点）实时估计各传感器的局部噪声方差，'
    '动态调整权重：噪声增大时自动降权，噪声减小时恢复权重。'
    '适合噪声水平随时间变化的场景。'
)

doc.add_paragraph(
    '（7）协方差最优融合（改进方法）：利用传感器之间的协方差矩阵计算最小方差权重，'
    'w = (1ᵀ·Σ⁻¹·1)⁻¹·Σ⁻¹·1。考虑了传感器噪声之间的相关性，'
    '理论上达到最小融合方差。'
)

doc.add_heading('4.2 仿真融合MSE对比', level=2)

doc.add_paragraph(
    '以真实信号x(t)为参考，计算各融合方法及单传感器信号的MSE：'
)

add_table(
    ['方法', 'MSE', 'RMSE'],
    [
        ['传感器#1（高精度）', '0.0249', '0.1579'],
        ['传感器#2（中等精度）', '0.1056', '0.3249'],
        ['传感器#3（低精度）', '0.2549', '0.5049'],
        ['简单平均融合', '0.0411', '0.2027'],
        ['加权平均融合（SNR加权）', '0.0197', '0.1403'],
        ['异常剔除+稳健融合', '0.0207', '0.1440'],
        ['中值融合', '0.0358', '0.1892'],
        ['Kalman滤波融合 ★', '0.0191', '0.1383'],
        ['自适应加权融合', '0.0392', '0.1980'],
        ['协方差最优融合', '0.0303', '0.1740'],
    ],
    caption='表7  融合前后MSE对比（★最优）'
)

doc.add_paragraph(
    'Kalman滤波融合以MSE=0.0191成为最优方法，比原最优SNR加权融合（0.0197）又提升了约3%。'
    'Kalman滤波器通过递归预测-更新机制，在每个时间步自适应地平衡模型预测和测量值，'
    '在3个传感器场景下展现出最优的估计精度。加权平均融合同样表现优异，'
    '赋予高精度传感器更大的权重（w₁=0.746, w₂=0.187, w₃=0.067），'
    '融合结果（0.0197）甚至优于最优单传感器#1（0.0249），验证了多传感器融合的有效性。'
)

doc.add_paragraph(
    '协方差最优融合（MSE=0.0303）考虑了传感器噪声之间的相关性，'
    '其权重分配为[0.573, 0.427, 0.0003]，几乎完全忽略低精度传感器#3。'
    '自适应加权融合（MSE=0.0392）在平稳噪声条件下与简单平均接近，'
    '其优势主要体现在噪声时变场景中。'
)

add_image_centered(os.path.join(FIG_DIR, 'Fig3-1_fusion_comparison.png'))

p = doc.add_paragraph()
run = p.add_run('图3  融合效果对比（前1秒放大视图及MSE柱状图）')
run.bold = True
run.font.size = Pt(10)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.add_heading('4.3 异常传感器鲁棒性分析', level=2)

doc.add_paragraph(
    '为评估各融合方法对异常传感器的抵抗能力，在传感器#2的2s后注入3.0的固定偏移，'
    '模拟传感器故障。对比正常情况和异常情况下的MSE：'
)

add_table(
    ['方法', '正常MSE', '异常传感器MSE', '退化幅度'],
    [
        ['简单平均', '0.0411', '0.6838', '+1563.81%'],
        ['加权平均(SNR)', '0.0197', '0.2437', '+1137.28%'],
        ['异常剔除+稳健融合', '0.0207', '0.2441', '+1077.71%'],
        ['中值融合', '0.0358', '0.0843', '+135.64%'],
        ['Kalman滤波', '0.0191', '0.2431', '+1170.85%'],
        ['自适应加权', '0.0392', '0.6928', '+1667.85%'],
        ['协方差最优', '0.0303', '1.1360', '+3651.36%'],
    ],
    caption='表8  异常传感器鲁棒性分析'
)

doc.add_paragraph(
    '中值融合对异常传感器具有最强的抵抗能力（退化仅135.64%），'
    '因为中位数完全不受极端值影响，在有偏置偏移的传感器#2存在时仍能给出稳定的估计。'
    '加权平均和Kalman滤波的退化幅度相当（约1100%~1170%），'
    '因为它们都根据噪声方差给传感器#2约18.7%的权重，偏移被部分带入融合结果。'
    '协方差最优融合退化最严重（+3651%），因为其权重依赖协方差矩阵的精确估计，'
    '而异常偏移破坏了协方差结构。在实际工业场景中，'
    '考虑到传感器可能随时出现故障，推荐采用中值融合作为首选鲁棒方法。'
)

doc.add_heading('4.4 实物三传感器融合验证', level=2)

doc.add_paragraph(
    '在实物三传感器数据上验证融合效果。'
    '三个MPU6050同时采集同一振动信号，通过TCA9548A实现I2C多路复用。'
)

add_table(
    ['场景', '传感器#1方差', '传感器#2方差', '传感器#3方差', '平均方差', '融合后方差', '降幅'],
    [
        ['Normal', '1.2e-5', '1.2e-5', '1.2e-5', '1.2e-5', '1.0e-5', '14.0%'],
        ['Impact', '0.0713', '0.0706', '0.0698', '0.0706', '0.0632', '10.5%'],
        ['Loose', '0.0084', '0.0089', '0.0092', '0.0088', '0.0060', '32.3%'],
    ],
    caption='表9  实物三传感器融合方差对比'
)

doc.add_paragraph(
    '实验结果显示：在Loose场景下，融合方差降幅达32.3%，'
    '与独立噪声的理论降幅1/N=33.3%高度吻合。'
    '这是因为松动导致的随机噪声在三传感器之间相关性较弱，'
    '平均融合有效地抑制了非相干噪声。'
)

doc.add_paragraph(
    '在Normal场景下降幅仅14%，在Impact场景下降幅仅10.5%，'
    '远低于理论值。这是因为Normal场景的噪声主要是共模的桌面环境振动，'
    'Impact场景的冲击信号在三传感器之间高度相关——'
    '三个MPU6050都感受到了相同的敲击。'
    '融合对相干信号没有抑制效果，这是信号处理的基本原理：'
    '平均融合只能降低不相关的噪声，不能降低相干信号。'
)

doc.add_paragraph(
    '这一发现具有重要的工程意义：在实际部署中，'
    '应当关注传感器噪声的去相关性设计（如空间分布、不同安装方式），'
    '以最大化融合收益。'
)

# ===================== 五、结论 =====================
doc.add_heading('五、结论与展望', level=1)

doc.add_paragraph('本报告围绕MEMS加速度计振动信号建模、异常检测与多传感器融合三大核心任务，'
                  '通过仿真建模与Arduino+MPU6050实物验证相结合的方式，'
                  '系统评估了各算法和融合策略的性能。主要结论如下：')

conclusions = [
    '（1）在传感器信号建模方面，建立了50Hz+150Hz的旋转机械振动仿真模型，'
    '设计了3个不同精度等级的传感器（SNR从20.1dB到9.7dB），'
    '并通过TCA9548A+3×MPU6050硬件平台实现了实物数据采集，'
    '三传感器一致性良好（相关系数0.66-0.84）。',

    '（2）在异常检测方面，优化后的基线方差比表现最佳（FAR=0.21%, MDR=20.89%），'
    '能同时检出冲击和噪声两种异常。差分阈值法以极低虚警率（0.03%）实现了对冲击突变的高效检测（MDR=31.29%）。'
    '基线Z-score相比滑动窗口Z-score检出率从1.29%提升至18.71%，验证了固定基线策略的有效性。'
    '参数敏感性分析表明阈值选择是影响漏检率的关键因素。',

    '（3）在多传感器融合方面，Kalman滤波融合取得最优MSE（0.0191），'
    '略优于SNR加权融合（0.0197），比最优单传感器（0.0249）提升23.1%。'
    '在异常传感器鲁棒性测试中，中值融合退化最小（+135.6%），是最稳健的融合方法。'
    '实物Loose场景下融合方差降幅达32.3%，接近理论极限33.3%。',
]
for c in conclusions:
    doc.add_paragraph(c, style='List Bullet')

doc.add_paragraph('展望与改进方向：')

future = [
    '（1）扩展异常类型：增加漂移异常、离群点异常、数据缺失等更多异常类型，'
    '验证各检测方法的通用性。',

    '（2）实现更先进的融合算法：如粒子滤波、D-S证据理论、联邦卡尔曼滤波等，'
    '进一步提升融合精度和鲁棒性。',

    '（3）增加振动源实验：在电机或振动台上采集数据，'
    '使FFT频谱中出现明确的主频成分，更好地验证频谱分析算法。',

    '（4）部署在线实时监测系统：将算法移植到嵌入式平台，'
    '实现在线的实时数据采集、异常检测与融合。',
]
for f in future:
    doc.add_paragraph(f, style='List Bullet')

# ===================== 六、组员分工 =====================
doc.add_heading('六、组员分工', level=1)

add_table(
    ['组员', '具体分工'],
    [
        ['薛力衔', '仿真建模与算法实现（MEMS_accelerometer_main.py）、'
         'Arduino固件开发（arduino_triple_mpu6050.ino）、'
         '实物数据采集与分析、实验报告撰写'],
        ['朱韧龙', '实物实验操作与数据采集、PPT制作与汇报准备、'
         '数据处理与图表可视化、代码调试与测试'],
    ],
    caption='表10  组员分工'
)

# ===================== 保存 =====================
out_path = os.path.join(BASE_DIR, 'SDM273_实验报告_薛力衔+朱韧龙.docx')
doc.save(out_path)
print(f'OK: {out_path}')
