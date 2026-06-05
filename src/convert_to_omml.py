"""
将SDM273实验报告中的文本公式替换为OMML格式（Word内置数学公式）
支持：分数、下标、上标、希腊字母、求和、绝对值等
"""
import copy
from docx import Document
from docx.oxml.ns import qn, nsmap
from docx.oxml import OxmlElement
import lxml.etree as etree

# ─────────────────────────────────────────────
# OMML 命名空间
# ─────────────────────────────────────────────
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

def m(tag):
    return f"{{{M}}}{tag}"

def w(tag):
    return f"{{{W}}}{tag}"

# ─────────────────────────────────────────────
# 基础 OMML 构建辅助函数
# ─────────────────────────────────────────────

def make_run(text, style=None):
    """创建一个 m:r 数学运行"""
    r = etree.Element(m("r"))
    if style:
        rpr = etree.SubElement(r, m("rPr"))
        sty = etree.SubElement(rpr, m("sty"))
        sty.set(m("val"), style)
    t = etree.SubElement(r, m("t"))
    t.text = text
    return r

def make_roman(text):
    """普通直立字体（非斜体）"""
    return make_run(text, style="p")

def make_italic(text):
    """斜体"""
    return make_run(text, style="i")

def make_frac(num_children, den_children):
    """分数"""
    f = etree.Element(m("f"))
    num = etree.SubElement(f, m("num"))
    den_el = etree.SubElement(f, m("den"))
    for c in num_children:
        num.append(c)
    for c in den_children:
        den_el.append(c)
    return f

def make_sub(base_children, sub_children):
    """下标"""
    s = etree.Element(m("sSub"))
    e = etree.SubElement(s, m("e"))
    sub = etree.SubElement(s, m("sub"))
    for c in base_children:
        e.append(c)
    for c in sub_children:
        sub.append(c)
    return s

def make_sup(base_children, sup_children):
    """上标"""
    sp = etree.Element(m("sSup"))
    e = etree.SubElement(sp, m("e"))
    sup = etree.SubElement(sp, m("sup"))
    for c in base_children:
        e.append(c)
    for c in sup_children:
        sup.append(c)
    return sp

def make_subsup(base_children, sub_children, sup_children):
    """上下标"""
    ssp = etree.Element(m("sSubSup"))
    e = etree.SubElement(ssp, m("e"))
    sub = etree.SubElement(ssp, m("sub"))
    sup = etree.SubElement(ssp, m("sup"))
    for c in base_children:
        e.append(c)
    for c in sub_children:
        sub.append(c)
    for c in sup_children:
        sup.append(c)
    return ssp

def make_nary(chr_val, sub_children, sup_children, body_children, limLoc="undOvr"):
    """大运算符（求和∑、积分等）"""
    nary = etree.Element(m("nary"))
    naryPr = etree.SubElement(nary, m("naryPr"))
    chrE = etree.SubElement(naryPr, m("chr"))
    chrE.set(m("val"), chr_val)
    limLocE = etree.SubElement(naryPr, m("limLoc"))
    limLocE.set(m("val"), limLoc)
    subE = etree.SubElement(nary, m("sub"))
    supE = etree.SubElement(nary, m("sup"))
    eE = etree.SubElement(nary, m("e"))
    for c in sub_children:
        subE.append(c)
    for c in sup_children:
        supE.append(c)
    for c in body_children:
        eE.append(c)
    return nary

def make_abs(children):
    """绝对值 |...|"""
    d = etree.Element(m("d"))
    dPr = etree.SubElement(d, m("dPr"))
    begChr = etree.SubElement(dPr, m("begChr"))
    begChr.set(m("val"), "|")
    endChr = etree.SubElement(dPr, m("endChr"))
    endChr.set(m("val"), "|")
    e = etree.SubElement(d, m("e"))
    for c in children:
        e.append(c)
    return d

def make_omath(children):
    """顶层 m:oMath 元素"""
    om = etree.Element(m("oMath"))
    for c in children:
        om.append(c)
    return om

# ─────────────────────────────────────────────
# 具体公式的 OMML 构建
# ─────────────────────────────────────────────

def build_formula_signal_model():
    """
    x(t) = A₁·sin(2πf₁t) + A₂·sin(2πf₂t)
    """
    children = [
        make_italic("x"),
        make_roman("("),
        make_italic("t"),
        make_roman(")"),
        make_roman(" = "),
        make_sub([make_italic("A")], [make_roman("1")]),
        make_roman(" \u00b7 sin(2\u03c0"),
        make_sub([make_italic("f")], [make_roman("1")]),
        make_italic("t"),
        make_roman(") + "),
        make_sub([make_italic("A")], [make_roman("2")]),
        make_roman(" \u00b7 sin(2\u03c0"),
        make_sub([make_italic("f")], [make_roman("2")]),
        make_italic("t"),
        make_roman(")"),
    ]
    return make_omath(children)

def build_formula_sensor_model():
    """
    yᵢ(t) = x(t) + bᵢ + vᵢ(t)
    """
    children = [
        make_sub([make_italic("y")], [make_italic("i")]),
        make_roman("("),
        make_italic("t"),
        make_roman(") = "),
        make_italic("x"),
        make_roman("("),
        make_italic("t"),
        make_roman(") + "),
        make_sub([make_italic("b")], [make_italic("i")]),
        make_roman(" + "),
        make_sub([make_italic("v")], [make_italic("i")]),
        make_roman("("),
        make_italic("t"),
        make_roman(")"),
    ]
    return make_omath(children)

def build_formula_zscore():
    """
    z(t) = |y(t) − μ(t)| / σ(t)
    """
    # 分子：|y(t) − μ(t)|
    abs_inner = [
        make_italic("y"),
        make_roman("("),
        make_italic("t"),
        make_roman(") \u2212 "),
        make_italic("\u03bc"),
        make_roman("("),
        make_italic("t"),
        make_roman(")"),
    ]
    frac_children = make_frac(
        [make_abs(abs_inner)],
        [
            make_italic("\u03c3"),
            make_roman("("),
            make_italic("t"),
            make_roman(")"),
        ]
    )
    children = [
        make_italic("z"),
        make_roman("("),
        make_italic("t"),
        make_roman(") = "),
        frac_children,
    ]
    return make_omath(children)

def build_formula_var_detect():
    """
    σ²_win > 2.5 × σ²_base
    """
    win = make_subsup(
        [make_italic("\u03c3")],
        [make_roman("win")],
        [make_roman("2")]
    )
    base = make_subsup(
        [make_italic("\u03c3")],
        [make_roman("base")],
        [make_roman("2")]
    )
    children = [
        win,
        make_roman(" > 2.5 \u00d7 "),
        base,
    ]
    return make_omath(children)

def build_formula_simple_avg():
    """
    ȳ(t) = (1/N) Σᵢ yᵢ(t)
    """
    frac = make_frac([make_roman("1")], [make_italic("N")])
    nary = make_nary(
        "\u2211",
        [make_italic("i")],
        [],
        [
            make_sub([make_italic("y")], [make_italic("i")]),
            make_roman("("),
            make_italic("t"),
            make_roman(")"),
        ]
    )
    children = [
        make_italic("\u0233"),   # ȳ  (Unicode y-bar: ȳ)
        make_roman("("),
        make_italic("t"),
        make_roman(") = "),
        frac,
        make_roman(" "),
        nary,
    ]
    return make_omath(children)

def build_formula_snr_weight():
    """
    wᵢ = SNRᵢ / Σⱼ SNRⱼ
    """
    frac = make_frac(
        [
            make_sub([make_roman("SNR")], [make_italic("i")]),
        ],
        [
            make_nary(
                "\u2211",
                [make_italic("j")],
                [],
                [make_sub([make_roman("SNR")], [make_italic("j")])]
            ),
        ]
    )
    children = [
        make_sub([make_italic("w")], [make_italic("i")]),
        make_roman(" = "),
        frac,
    ]
    return make_omath(children)

def build_formula_cov_weight():
    """
    w = (1ᵀ·Σ⁻¹·1)⁻¹·Σ⁻¹·1
    """
    # Σ⁻¹
    def sigma_inv():
        return make_sup([make_italic("\u03a3")], [make_roman("\u22121")])

    # 括号内: 1ᵀ·Σ⁻¹·1
    d = etree.Element(m("d"))
    dPr = etree.SubElement(d, m("dPr"))
    begChr = etree.SubElement(dPr, m("begChr"))
    begChr.set(m("val"), "(")
    endChr = etree.SubElement(dPr, m("endChr"))
    endChr.set(m("val"), ")")
    e = etree.SubElement(d, m("e"))
    e.append(make_sup([make_roman("1")], [make_roman("T")]))
    e.append(make_roman(" \u00b7 "))
    e.append(sigma_inv())
    e.append(make_roman(" \u00b7 1"))

    outer = make_sup([d], [make_roman("\u22121")])

    children = [
        make_italic("w"),
        make_roman(" = "),
        outer,
        make_roman(" \u00b7 "),
        sigma_inv(),
        make_roman(" \u00b7 1"),
    ]
    return make_omath(children)

def build_formula_var_ratio():
    """
    σ²_win / σ²_base > threshold
    """
    win = make_subsup(
        [make_italic("\u03c3")],
        [make_roman("win")],
        [make_roman("2")]
    )
    base = make_subsup(
        [make_italic("\u03c3")],
        [make_roman("base")],
        [make_roman("2")]
    )
    children = [
        make_frac([win], [base]),
        make_roman(" > threshold"),
    ]
    return make_omath(children)

# ─────────────────────────────────────────────
# 将 OMML 元素包装为段落替换
# ─────────────────────────────────────────────

def replace_para_with_omml(para, omath_elem):
    """
    清除段落内容，插入 OMML 公式（m:oMathPara > m:oMath）
    保留段落原有格式（对齐、间距等）
    """
    p_elem = para._element

    # 保存段落属性
    pPr = p_elem.find(w("pPr"))

    # 清除所有 run 和内容
    for child in list(p_elem):
        if child.tag != w("pPr"):
            p_elem.remove(child)

    # 创建 m:oMathPara
    oMathPara = etree.Element(m("oMathPara"))
    # 公式居中
    oMathParaPr = etree.SubElement(oMathPara, m("oMathParaPr"))
    jc = etree.SubElement(oMathParaPr, m("jc"))
    jc.set(m("val"), "center")
    oMathPara.append(omath_elem)
    p_elem.append(oMathPara)

def replace_inline_formula(para, formula_text, omath_elem):
    """
    在段落内找到文本段落（整行是公式），替换为 OMML
    """
    if para.text.strip() == formula_text.strip():
        replace_para_with_omml(para, omath_elem)
        return True
    return False


# ─────────────────────────────────────────────
# 主处理逻辑
# ─────────────────────────────────────────────

INPUT  = "SDM273_实验报告_薛力衔+朱韧龙.docx"
OUTPUT = "SDM273_实验报告_薛力衔+朱韧龙_OMML.docx"

doc = Document(INPUT)

# 映射：段落索引 → 公式构建函数
# 先扫描段落内容，精确匹配
FORMULA_MAP = {
    49: build_formula_signal_model,   # x(t) = A₁·sin(...)
    52: build_formula_sensor_model,   # yᵢ(t) = x(t) + bᵢ + vᵢ(t)
}

# 在正文文字中替换内联公式（段落内夹杂公式的情况）
# 我们用 "嵌入 oMath" 方式处理：先替换整段为纯公式段落
# 然后对夹杂文字的段落，做文字内嵌

replaced = []

for idx, para in enumerate(doc.paragraphs):
    text = para.text.strip()

    if idx == 49 and "x(t)" in text and "A₁" in text:
        replace_para_with_omml(para, build_formula_signal_model())
        replaced.append((idx, "x(t) 信号模型"))

    elif idx == 52 and "yᵢ(t)" in text:
        replace_para_with_omml(para, build_formula_sensor_model())
        replaced.append((idx, "yᵢ(t) 传感器模型"))

    # 段落75: z-score 计算公式 (内联)
    elif idx == 75 and "z(t)=|y(t)-μ(t)|/σ(t)" in text.replace(" ", ""):
        # 这是内嵌在文字中的公式，需要拆分
        # 找到公式所在run并替换
        pass  # 见下方 inline 处理

print("独立公式行替换完成:")
for r in replaced:
    print(f"  段落[{r[0]}]: {r[1]}")

# ─── 处理内联公式（夹杂在文字中的公式） ───

def insert_omath_inline(para, pre_text, omath_elem, post_text):
    """
    将段落内容替换为：pre_text + OMML + post_text
    保留原段落的 pPr（格式）
    """
    p_elem = para._element
    pPr = p_elem.find(w("pPr"))

    # 清除所有 run
    for child in list(p_elem):
        if child.tag != w("pPr"):
            p_elem.remove(child)

    # 原始段落的 run 属性（字体等）
    orig_rPr = None
    # 我们用简单文本 run
    def make_w_run(txt, rPr=None):
        r = etree.Element(w("r"))
        if rPr is not None:
            r.append(copy.deepcopy(rPr))
        t = etree.SubElement(r, w("t"))
        t.text = txt
        if txt.startswith(" ") or txt.endswith(" "):
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        return r

    if pre_text:
        p_elem.append(make_w_run(pre_text))
    p_elem.append(omath_elem)
    if post_text:
        p_elem.append(make_w_run(post_text))

# 处理段落75: z(t)=|y(t)-μ(t)|/σ(t)
para75 = doc.paragraphs[75]
text75 = para75.text
# 找到公式的位置
formula_marker = "z(t)=|y(t)-μ(t)|/σ(t)"
# 实际文字可能有空格变体，用更宽松匹配
if "z(t)=" in text75 and "μ(t)" in text75 and "σ(t)" in text75:
    # 拆出：前缀 + 后缀
    # 原文：...归一化：z(t)=|y(t)-μ(t)|/σ(t)。若z(t)>3.0...
    # 我们把整段中的公式部分提取为OMML
    # 简单起见：找到"归一化："后面的公式，替换为 OMML
    prefix = "（1）滑动窗口Z-score（原始方法）：计算滑动窗口内的均值μ和标准差σ，将当前值归一化："
    suffix = '\u3002\u82e5z(t)>3.0\uff083\u03c3\u51c6\u5219\uff09\uff0c\u5224\u4e3a\u5f02\u5e38\u3002\u7f3a\u70b9\uff1a\u7a97\u53e3\u5185\u82e5\u5305\u542b\u5f02\u5e38\u70b9\uff0c\u5f02\u5e38\u4fe1\u53f7\u4e5f\u88ab\u201c\u6b63\u5e38\u5316\u201d\uff0c\u5bfc\u81f4\u6f0f\u68c0\u3002'
    insert_omath_inline(para75, prefix, build_formula_zscore(), suffix)
    print("段落[75] z-score公式已内嵌")

# 处理段落76: σ²_win > 2.5×σ²_base
para76 = doc.paragraphs[76]
text76 = para76.text
if "σ²_win" in text76 and "σ²_base" in text76:
    prefix76 = "（2）滑动窗口方差检测（原始方法）：计算窗口内信号方差"
    middle76_omml = build_formula_var_detect()
    suffix76 = "，以前若干窗口方差均值为基准，当方差比超过阈值时判为异常。缺点：窗口内异常点同样会抬高基准方差。"
    insert_omath_inline(para76, prefix76, middle76_omml, suffix76)
    print("段落[76] 方差检测公式已内嵌")

# 处理段落102: ȳ(t) = (1/N) Σᵢ yᵢ(t)
para102 = doc.paragraphs[102]
text102 = para102.text
if "1/N" in text102 and "Σᵢ" in text102:
    prefix102 = "（1）简单平均融合："
    suffix102 = "。理论噪声方差降幅为1/N，但假设各传感器噪声独立同分布，实际中噪声可能存在相关性。"
    insert_omath_inline(para102, prefix102, build_formula_simple_avg(), suffix102)
    print("段落[102] 简单平均融合公式已内嵌")

# 处理段落103: wᵢ = SNRᵢ / Σⱼ SNRⱼ
para103 = doc.paragraphs[103]
text103 = para103.text
if "wᵢ" in text103 and "SNRᵢ" in text103:
    prefix103 = "（2）SNR加权平均融合：基于信噪比分配权重，"
    suffix103 = "。信噪比越高、噪声越小的传感器获得更大权重。"
    insert_omath_inline(para103, prefix103, build_formula_snr_weight(), suffix103)
    print("段落[103] SNR加权公式已内嵌")

# 处理段落108: w = (1ᵀ·Σ⁻¹·1)⁻¹·Σ⁻¹·1
para108 = doc.paragraphs[108]
text108 = para108.text
if "1ᵀ" in text108 and "Σ⁻¹" in text108:
    prefix108 = "（7）协方差最优融合（改进方法）：利用传感器之间的协方差矩阵计算最小方差权重，"
    suffix108 = "。考虑了传感器噪声之间的相关性，理论上达到最小融合方差。"
    insert_omath_inline(para108, prefix108, build_formula_cov_weight(), suffix108)
    print("段落[108] 协方差最优融合公式已内嵌")

doc.save(OUTPUT)
print(f"\n已保存：{OUTPUT}")
