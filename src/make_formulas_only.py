"""
SDM273 MEMS加速度计报告 — 仅含公式的OMML Word文档
"""
from docx import Document
import lxml.etree as etree

M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

def m(tag): return f"{{{M}}}{tag}"
def w(tag): return f"{{{W}}}{tag}"

# ── OMML helpers ────────────────────────────────────────────────────────────

def mf(text):
    r = etree.Element(m("r"))
    rPr = etree.SubElement(r, m("rPr"))
    sty = etree.SubElement(rPr, m("sty")); sty.set(m("val"), "i")
    t = etree.SubElement(r, m("t")); t.text = text
    return r

def mr(text):
    r = etree.Element(m("r"))
    t = etree.SubElement(r, m("t")); t.text = text
    return r

def m_sub(b, s):
    x = etree.Element(m("sSub"))
    e = etree.SubElement(x, m("e")); su = etree.SubElement(x, m("sub"))
    for c in b: e.append(c); return x

def m_sup(base_kids, sup_kids):
    sp = etree.Element(m("sSup"))
    e = etree.SubElement(sp, m("e")); su = etree.SubElement(sp, m("sup"))
    for c in base_kids: e.append(c)
    for c in sup_kids: su.append(c)
    return sp

def m_subsup(base_kids, sub_kids, sup_kids):
    ssp = etree.Element(m("sSubSup"))
    e = etree.SubElement(ssp, m("e")); su = etree.SubElement(ssp, m("sub")); sp2 = etree.SubElement(ssp, m("sup"))
    for c in base_kids: e.append(c)
    for c in sub_kids: su.append(c)
    for c in sup_kids: sp2.append(c)
    return ssp

def m_frac(n, d):
    f = etree.Element(m("f"))
    num = etree.SubElement(f, m("num")); den = etree.SubElement(f, m("den"))
    for c in n: num.append(c); return f

def m_abs(kids):
    d = etree.Element(m("d"))
    dPr = etree.SubElement(d, m("dPr"))
    bc = etree.SubElement(dPr, m("begChr")); bc.set(m("val"), "|")
    ec = etree.SubElement(dPr, m("endChr")); ec.set(m("val"), "|")
    e = etree.SubElement(d, m("e"))
    for c in kids: e.append(c)
    return d

def m_nary(chr_val, sub_kids, body_kids):
    n = etree.Element(m("nary"))
    nPr = etree.SubElement(n, m("naryPr"))
    c = etree.SubElement(nPr, m("chr")); c.set(m("val"), chr_val)
    sub = etree.SubElement(n, m("sub")); sup = etree.SubElement(n, m("sup"))
    eb = etree.SubElement(n, m("e"))
    for c in sub_kids: sub.append(c)
    for c in body_kids: eb.append(c)
    return n

def m_omath(children):
    om = etree.Element(m("oMath"))
    for c in children: om.append(c)
    return om

def make_para(omath):
    """创建居中公式段落"""
    omp = etree.Element(m("oMathPara"))
    ompPr = etree.SubElement(omp, m("oMathParaPr"))
    jc = etree.SubElement(ompPr, m("jc")); jc.set(m("val"), "center")
    omp.append(omath)
    p = etree.Element(w("p"))
    p.append(omp)
    return p

# ── 公式 ────────────────────────────────────────────────────────────────────

def f1():  # x(t) = A₁·sin(2πf₁t) + A₂·sin(2πf₂t)
    children = [
        mf("x"), mr("("), mf("t"), mr(") = "),
        m_subsup([mf("A")], [mr("1")], []),
        mr(" \u00b7 sin(2\u03c0"),
        m_subsup([mf("f")], [mr("1")], []),
        mf("t"), mr(") + "),
        m_subsup([mf("A")], [mr("2")], []),
        mr(" \u00b7 sin(2\u03c0"),
        m_subsup([mf("f")], [mr("2")], []),
        mf("t"), mr(")"),
    ]
    return m_omath(children)

def f2():  # yᵢ(t) = x(t) + bᵢ + vᵢ(t)
    children = [
        m_sub([mf("y")], [mf("i")]),
        mr("("), mf("t"), mr(") = "),
        mf("x"), mr("("), mf("t"), mr(") + "),
        m_sub([mf("b")], [mf("i")]),
        mr(" + "),
        m_sub([mf("v")], [mf("i")]),
        mr("("), mf("t"), mr(")"),
    ]
    return m_omath(children)

def f3():  # z(t) = |y(t)−μ(t)|/σ(t)
    abs_inner = [
        mf("y"), mr("("), mf("t"), mr(") \u2212 "),
        mf("\u03bc"), mr("("), mf("t"), mr(")"),
    ]
    children = [
        mf("z"), mr("("), mf("t"), mr(") = "),
        m_frac([m_abs(abs_inner)],
               [mf("\u03c3"), mr("("), mf("t"), mr(")")]),
    ]
    return m_omath(children)

def f4():  # σ²_win > 2.5 × σ²_base
    children = [
        m_subsup([mf("\u03c3")], [mr("win")], [mr("2")]),
        mr(" > 2.5 \u00d7 "),
        m_subsup([mf("\u03c3")], [mr("base")], [mr("2")]),
    ]
    return m_omath(children)

def f5():  # ȳ(t) = (1/N) Σᵢ yᵢ(t)
    children = [
        mf("\u0233"), mr("("), mf("t"), mr(") = "),
        m_frac([mr("1")], [mf("N")]),
        mr(" "),
        m_nary("\u2211", [mf("i")],
               [m_sub([mf("y")], [mf("i")]), mr("("), mf("t"), mr(")")]),
    ]
    return m_omath(children)

def f6():  # wᵢ = SNRᵢ / Σⱼ SNRⱼ
    children = [
        m_sub([mf("w")], [mf("i")]),
        mr(" = "),
        m_frac(
            [m_sub([mr("SNR")], [mf("i")])],
            [m_nary("\u2211", [mf("j")],
                    [m_sub([mr("SNR")], [mf("j")])])],
        ),
    ]
    return m_omath(children)

def f7():  # w = (1ᵀ·Σ⁻¹·1)⁻¹·Σ⁻¹·1
    def si(): return m_sup([mf("\u03a3")], [mr("\u22121")])
    def par1():  # (1ᵀ·Σ⁻¹·1)
        g = etree.Element(m("d"))
        gPr = etree.SubElement(g, m("dPr"))
        bc = etree.SubElement(gPr, m("begChr")); bc.set(m("val"), "(")
        ec = etree.SubElement(gPr, m("endChr")); ec.set(m("val"), ")")
        e = etree.SubElement(g, m("e"))
        e.append(m_sup([mr("1")], [mr("T")]))
        e.append(mr(" \u00b7 ")); e.append(si())
        e.append(mr(" \u00b7 1"))
        return g
    outer = m_sup([par1()], [mr("\u22121")])
    children = [
        mf("w"), mr(" = "), outer,
        mr(" \u00b7 "), si(),
        mr(" \u00b7 1"),
    ]
    return m_omath(children)

# ── 构建文档 ────────────────────────────────────────────────────────────────

doc = Document()
doc.add_paragraph("SDM273 公式汇总")

formulas = [
    ("x(t) = A₁·sin(2πf₁t) + A₂·sin(2πf₂t)", f1),
    ("yᵢ(t) = x(t) + bᵢ + vᵢ(t)", f2),
    ("z(t) = |y(t)−μ(t)|/σ(t)", f3),
    ("σ²_win > 2.5 × σ²_base", f4),
    ("ȳ(t) = (1/N) Σᵢ yᵢ(t)", f5),
    ("wᵢ = SNRᵢ / Σⱼ SNRⱼ", f6),
    ("w = (1ᵀ·Σ⁻¹·1)⁻¹·Σ⁻¹·1", f7),
]

for i, (label, fn) in enumerate(formulas, 1):
    p_label = doc.add_paragraph(f"公式{i}：{label}")
    p_label.alignment = 1  # center
    p_formula = doc.add_paragraph()
    p_formula.alignment = 1
    omp = etree.Element(m("oMathPara"))
    ompPr = etree.SubElement(omp, m("oMathParaPr"))
    jc = etree.SubElement(ompPr, m("jc")); jc.set(m("val"), "center")
    omp.append(fn())
    p_formula._element.append(omp)

OUT = "C:/Users/lenovo/Desktop/MEMS_加速度计大作业/SDM273_公式_OMML.docx"
doc.save(OUT)
print(f"已保存: {OUT}")
