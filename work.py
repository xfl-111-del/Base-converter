# -*- coding: utf-8 -*-
"""
进位制转换步骤演示器
------------------------------------------------------------
用途：把输入的十进制数，转换成 2 ~ 36 中任意一种进制，并逐步展示过程
· 窗口标题：进位制转换步骤演示器；窗口大小可自由拖动改变
· 顶部：输入框（填十进制数）+ 紧邻右边的「转换」按钮
· 输入框下方紧挨着下拉框：选择要转换成哪种进制（2 ~ 36）
· 窗口一直保持打开，直到使用者主动关闭
"""

import tkinter as tk
from tkinter import ttk
from fractions import Fraction

DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MAX_FRAC_DIGITS = 12          # 小数部分最多演示的位数
MAX_INPUT_LEN = 48            # 输入长度上限
COMMON_NAMES = {2: "二进制", 8: "八进制", 10: "十进制", 16: "十六进制",
                3: "三进制", 4: "四进制", 5: "五进制", 6: "六进制", 7: "七进制",
                9: "九进制", 12: "十二进制", 20: "二十进制", 32: "三十二进制",
                36: "三十六进制"}

# ---------------------------------------------------------------- 颜色
BG_APP = "#eef1f6"
CARD = "#ffffff"
ACCENT = "#2563eb"
ACCENT_DARK = "#1d4ed8"
BORDER = "#cbd5e1"
TEXT_MAIN = "#1f2933"
TEXT_DIM = "#78828f"
OK_GREEN = "#0f9d58"
CALC_BLUE = "#0b6e99"
WARN_AMBER = "#b45309"
ERR_RED = "#c0392b"

FONT_UI = "Microsoft YaHei UI"
FONT_MONO = "Consolas"


class ConvertError(Exception):
    """输入不合法时抛出，直接把中文提示显示给使用者"""


# ---------------------------------------------------------------- 数值格式
def fmt_num(value, places=MAX_FRAC_DIGITS):
    """把 Fraction 渲染成十进制字符串：能除尽就精确显示，除不尽保留 places 位并加省略号"""
    negative = value < 0
    value = abs(value)
    denom = value.denominator
    whole = value.numerator // denom
    rem = value.numerator % denom
    text = str(whole)
    if rem:
        buf = []
        while rem and len(buf) < places:
            rem *= 10
            buf.append(str(rem // denom))
            rem %= denom
        text += "." + "".join(buf)
        if rem:
            text += "…"
    return ("-" if negative else "") + text


def digit_hint(value):
    """数值 >=10 时补一句「即 10」这样的说明"""
    ch = DIGITS[value]
    return "" if ch.isdigit() else f"（即 {value}）"


def base_name(base):
    name = COMMON_NAMES.get(base)
    return f"{base} 进制（{name}）" if name else f"{base} 进制"


# ---------------------------------------------------------------- 解析十进制输入
def parse_decimal(raw):
    """把输入解析为十进制数：{正负号, 整数位, 小数位, 精确值}"""
    s = raw.strip()
    for ch in (" ", "\t", "\u3000", "_"):
        s = s.replace(ch, "")
    s = s.replace("。", ".").replace("．", ".").replace("＋", "+").replace("－", "-").replace("—", "-")

    if not s:
        raise ConvertError("请先在上方输入框里写下要转换的十进制数。")
    if len(s) > MAX_INPUT_LEN:
        raise ConvertError(f"数字太长了（超过 {MAX_INPUT_LEN} 个字符），演示器只演示这个范围以内的数。")

    negative = False
    if s[0] in "+-":
        negative = s[0] == "-"
        s = s[1:]
        if not s:
            raise ConvertError("只写了正负号，后面缺少数字。")

    if s.count(".") > 1:
        raise ConvertError("一个数里只能出现一个小数点。")
    if "." in s:
        int_part, _, frac_part = s.partition(".")
    else:
        int_part, frac_part = s, ""
    if not int_part and not frac_part:
        raise ConvertError("缺少数字。")
    if not int_part:
        int_part = "0"

    for ch in int_part + frac_part:
        if ch not in "0123456789":
            tip = "小数点请用英文句点“.”" if ch in ",，" else "字母、0x 前缀等都不接受"
            raise ConvertError(
                f"这里只接收十进制数，发现了一个不属于 0~9 的字符“{ch}”（{tip}）。"
            )

    int_value = int(int_part)
    frac_value = Fraction(int(frac_part), 10 ** len(frac_part)) if frac_part else Fraction(0)

    return {
        "negative": negative,
        "int_digits": [int(c) for c in int_part],
        "frac_digits": [int(c) for c in frac_part],
        "int_value": int_value,
        "frac_value": frac_value,
        "total": Fraction(int_value) + frac_value,
        "src_text": int_part + ("." + frac_part if frac_part else ""),
    }


# ---------------------------------------------------------------- 进制换算
def int_to_base(value, base):
    """整数部分：除基取余，返回 (数字串, 步骤行[(被除数, 商, 余数)])"""
    if value == 0:
        return "0", []
    rows, rems, q = [], [], value
    while q > 0:
        nq, r = divmod(q, base)
        rows.append((q, nq, r))
        rems.append(r)
        q = nq
    return "".join(DIGITS[r] for r in reversed(rems)), rows


def frac_to_base(value, base, limit=MAX_FRAC_DIGITS):
    """小数部分：乘基取整，返回 (数字串, 步骤行, 是否没除尽, 循环节起始位或 None)"""
    rows, digits, cur = [], [], value
    seen, cycle_start = {}, None
    while cur != 0 and len(digits) < limit:
        if cur in seen:                      # 余数重复出现，说明进入循环
            cycle_start = seen[cur]
            break
        seen[cur] = len(digits)
        prod = cur * base
        d = prod.numerator // prod.denominator
        digits.append(d)
        rows.append((cur, prod, d))
        cur = prod - d
    return "".join(DIGITS[d] for d in digits), rows, cur != 0, cycle_start


def value_in_base(info, base, frac_limit=8):
    """同一数值写成任意进制（用于速查表）"""
    ip, _ = int_to_base(info["int_value"], base)
    sign = "-" if info["negative"] else ""
    if info["frac_value"] == 0:
        return sign + ip
    fp, _, cut, cycle = frac_to_base(info["frac_value"], base, frac_limit)
    tail = "…" if (cut or cycle is not None) else ""
    return sign + ip + "." + fp + tail


# ---------------------------------------------------------------- 生成演示文本
def build_report(raw, target):
    """返回 [(文字, 标签), ...]，标签用于着色，None 表示正文"""
    info = parse_decimal(raw)
    sign = "-" if info["negative"] else ""
    int_value, frac_value = info["int_value"], info["frac_value"]

    ip_str, rows = int_to_base(int_value, target)
    if frac_value:
        fp_str, frows, cut, cycle = frac_to_base(frac_value, target)
    else:
        fp_str, frows, cut, cycle = "", [], False, None
    truncated = bool(fp_str) and (cut or cycle is not None)
    result = ip_str + ("." + fp_str + ("…" if truncated else "") if fp_str else "")

    out = []

    def add(text="", tag=None):
        out.append((text, tag))

    sec = [0]
    CN_NUM = "一二三四五六七八九十"

    def section(title):
        sec[0] += 1
        add(f"{CN_NUM[sec[0] - 1]}、{title}", "h1")

    # ---------------- 抬头
    add(f"{sign}{info['src_text']}（10 进制）  →  {sign}{result}（{target} 进制）", "title")
    add(f"目标进制：{base_name(target)}。", "note")
    if info["negative"]:
        add("这是负数：过程按绝对值计算，最后在结果前保留负号。", "note")

    # ---------------- 一、拆开这个数
    section("先把十进制数拆成整数部分和小数部分")
    if frac_value:
        add(f"整数部分 = {int_value}", "mono")
        add(f"小数部分 = {fmt_num(frac_value)}", "mono")
        add("两部分分别用不同的方法转换：整数部分「除基取余」，小数部分「乘基取整」。", "note")
    else:
        add(f"整数部分 = {int_value}，没有小数部分，只需要「除基取余」一步。", "mono")

    # ---------------- 二、整数部分：除基取余
    section(f"整数部分 {int_value} → {target} 进制（除基取余法）")
    add(f"规则：不断用 {target} 去除，记下余数，商再作为下一次的被除数，直到商为 0；"
        f"最后把余数从下往上倒着读。", "note")
    if int_value == 0:
        add("整数部分是 0，任何进制下都写 0。", "mono")
    else:
        for q, nq, r in rows:
            add(f"{q} ÷ {target} = {nq} …… 余 {DIGITS[r]}{digit_hint(r)}", "mono")
        add("商已经为 0，停止。余数从下往上读 → "
            + " ".join(DIGITS[r] for r in reversed([row[2] for row in rows]))
            + f" → {ip_str}", "calc")
        add(f"所以整数部分在 {target} 进制下是：{ip_str}", "calc")

    # ---------------- 三、小数部分：乘基取整
    if frac_value:
        section(f"小数部分 {fmt_num(frac_value)} → {target} 进制（乘基取整法）")
        add(f"规则：不断用 {target} 去乘，取出乘积的整数部分，剩下的小数部分继续乘，"
            f"整数部分从上往下顺着读。", "note")
        for cur, prod, d in frows:
            add(f"{fmt_num(cur)} × {target} = {fmt_num(prod)} → 取整 {DIGITS[d]}{digit_hint(d)}", "mono")
        if cycle is not None:
            add(f"余数开始重复，进入循环：从第 {cycle + 1} 位起循环，循环节是「{fp_str[cycle:]}」，"
                f"可以无限写下去，这里用省略号收尾。", "warn")
        elif cut:
            add(f"乘了 {MAX_FRAC_DIGITS} 次仍未归零，说明不会除尽，这里按 {MAX_FRAC_DIGITS} 位截断展示。", "warn")
        add(f"整数部分从上往下读 → .{fp_str}", "calc")

    # ---------------- 四、结果与验算
    section("结果与验算")
    add(f"{sign}{fmt_num(info['total'])}（10 进制） = {sign}{result}（{target} 进制）", "ok")

    if int_value == 0 and not frac_value:
        add("原数为 0，任何进制下都是 0。", "note")
    else:
        abs_text = fmt_num(info["total"])
        add(f"验算：把 {sign}{result} 按位权展开，看能不能还原成 {abs_text}", "h2")
        terms = []
        for i, ch in enumerate(ip_str):
            d = DIGITS.index(ch)
            w = len(ip_str) - 1 - i
            add(f"{ch} × {target}^{w} = {d} × {target ** w} = {d * (target ** w)}", "mono")
            terms.append(str(d * (target ** w)))
        if len(terms) > 1:
            add("整数部分求和：" + " + ".join(terms) + f" = {int_value}", "calc")
        else:
            add(f"整数部分：{terms[0]}", "calc")

        if fp_str:
            acc = Fraction(0)
            for i, ch in enumerate(fp_str):
                d = DIGITS.index(ch)
                w = i + 1
                piece = Fraction(d, target ** w)
                acc += piece
                add(f"{ch} × {target}^-{w} = {d} ÷ {target ** w} = {fmt_num(piece)}", "mono")
            if truncated:
                add(f"小数部分求和（只算写出来的这些位）：{fmt_num(acc)}，"
                    f"再加上后面无穷多位才等于原数。", "calc")
            else:
                add(f"小数部分求和：{fmt_num(acc)}", "calc")
                tail = "的绝对值" if info["negative"] else ""
                add(f"合计 = {int_value} + {fmt_num(acc)} = {abs_text}，与原数{tail}一致，转换正确。", "ok")

    # ---------------- 五、速查表
    section("同一个数在 2 ~ 36 进制下的写法")
    add("格式为「进制: 数值」，带 * 的是这次的目标进制；小数最多显示 8 位。", "note")
    cells = [f"{b}{'*' if b == target else ' '}: {value_in_base(info, b)}" for b in range(2, 37)]
    ncols, nrows = 3, -(-len(cells) // 3)
    columns = [cells[i * nrows:(i + 1) * nrows] for i in range(ncols)]
    widths = [max((len(c) for c in col), default=0) + 4 for col in columns]
    for r in range(nrows):
        line = "".join(
            (columns[i][r].ljust(widths[i]) if r < len(columns[i]) else " " * widths[i])
            for i in range(ncols)
        )
        add(line.rstrip(), "mono")

    return out


# ---------------------------------------------------------------- 界面
class ConverterApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("进位制转换步骤演示器")
        self.root.configure(bg=BG_APP)
        self.root.minsize(600, 460)
        self._center(880, 680)
        self._init_style()

        self.base_var = tk.StringVar(value=base_name(2))
        self.status_var = tk.StringVar(value="输入十进制数 → 选好目标进制 → 点「转换」（回车也行）")

        self._build_ui()
        self._show_welcome()

    # ---------- 基础
    @staticmethod
    def _label_to_base(label):
        return int(label.split(" ")[0])

    def _center(self, w, h):
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 3)}")

    def _init_style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TCombobox", fieldbackground=CARD, background=CARD,
                        bordercolor=BORDER, arrowcolor=TEXT_MAIN, padding=6)
        style.map("TCombobox", fieldbackground=[("readonly", CARD)],
                  bordercolor=[("focus", ACCENT)])
        self.root.option_add("*TCombobox*Listbox.font", (FONT_UI, 11))
        self.root.option_add("*TCombobox*Listbox.background", CARD)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        style.configure("Vertical.TScrollbar", background="#c7d0dc", troughcolor=CARD,
                        bordercolor=CARD, arrowcolor=TEXT_DIM)

    # ---------- 布局
    def _build_ui(self):
        outer = tk.Frame(self.root, bg=BG_APP)
        outer.pack(fill="both", expand=True, padx=16, pady=14)
        outer.grid_rowconfigure(2, weight=1)
        outer.grid_columnconfigure(0, weight=1)

        # 第 1 行：输入框 + 紧邻右边的「转换」按钮
        top = tk.Frame(outer, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(0, weight=1)

        self.entry = tk.Entry(top, font=(FONT_MONO, 15), bg=CARD, fg=TEXT_MAIN,
                              relief="flat", insertbackground=ACCENT, bd=0)
        self.entry.grid(row=0, column=0, sticky="nsew", padx=(12, 8), pady=8)
        self.entry.bind("<Return>", lambda e: self.convert())
        self.entry.bind("<KP_Enter>", lambda e: self.convert())

        self.convert_btn = tk.Button(
            top, text="转换", command=self.convert,
            font=(FONT_UI, 12, "bold"), bg=ACCENT, fg="white",
            activebackground=ACCENT_DARK, activeforeground="white",
            relief="flat", bd=0, padx=22, pady=8, cursor="hand2",
        )
        self.convert_btn.grid(row=0, column=1, sticky="nsew")   # 与输入框完全贴合

        # 第 2 行：紧挨在输入框下方的目标进制下拉框
        picker = tk.Frame(outer, bg=BG_APP)
        picker.grid(row=1, column=0, sticky="w", pady=(0, 10))
        self.combo = ttk.Combobox(
            picker, textvariable=self.base_var, state="readonly",
            values=[base_name(b) for b in range(2, 37)],
            width=18, font=(FONT_UI, 11),
        )
        self.combo.pack(side="left")
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.convert(silent=True))
        tk.Label(picker, text="← 要转换成的目标进制", bg=BG_APP, fg=TEXT_DIM,
                 font=(FONT_UI, 9)).pack(side="left", padx=(8, 0))

        # 第 3 行：步骤显示区（随窗口拉伸）
        card = tk.Frame(outer, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.grid(row=2, column=0, sticky="nsew")
        card.grid_rowconfigure(0, weight=1)
        card.grid_columnconfigure(0, weight=1)

        self.text = tk.Text(
            card, bg=CARD, fg=TEXT_MAIN, relief="flat", bd=0, wrap="word",
            font=(FONT_UI, 10), padx=16, pady=12, spacing1=1, spacing3=1,
            insertwidth=0, cursor="arrow", highlightthickness=0,
        )
        self.text.grid(row=0, column=0, sticky="nsew")
        bar = ttk.Scrollbar(card, orient="vertical", command=self.text.yview,
                            style="Vertical.TScrollbar")
        bar.grid(row=0, column=1, sticky="ns")
        self.text.configure(yscrollcommand=bar.set)

        self._config_tags()
        self.text.bind("<Key>", self._readonly)
        self.text.bind("<<Paste>>", self._readonly)
        self.text.bind("<<Cut>>", self._readonly)

        tk.Label(outer, textvariable=self.status_var, bg=BG_APP, fg=TEXT_DIM,
                 font=(FONT_UI, 9), anchor="w").grid(row=3, column=0, sticky="ew", pady=(6, 0))

    def _config_tags(self):
        t = self.text
        t.tag_configure("title", font=(FONT_UI, 13, "bold"), foreground=ACCENT, spacing3=4)
        t.tag_configure("h1", font=(FONT_UI, 11, "bold"), foreground="#111827",
                        spacing1=14, spacing3=4)
        t.tag_configure("h2", font=(FONT_UI, 10, "bold"), foreground="#334155",
                        spacing1=8, spacing3=2)
        t.tag_configure("note", font=(FONT_UI, 9), foreground=TEXT_DIM, spacing3=2)
        t.tag_configure("mono", font=(FONT_MONO, 10), foreground="#263238",
                        lmargin1=22, lmargin2=22, spacing1=1)
        t.tag_configure("calc", font=(FONT_MONO, 10, "bold"), foreground=CALC_BLUE,
                        lmargin1=10, lmargin2=10, spacing1=3)
        t.tag_configure("ok", font=(FONT_MONO, 11, "bold"), foreground=OK_GREEN,
                        lmargin1=10, lmargin2=10, spacing1=8, spacing3=4)
        t.tag_configure("warn", font=(FONT_UI, 9), foreground=WARN_AMBER,
                        lmargin1=10, lmargin2=10)
        t.tag_configure("err", font=(FONT_UI, 10, "bold"), foreground=ERR_RED, spacing1=6)

    @staticmethod
    def _readonly(event):
        if event.keysym in ("Left", "Right", "Up", "Down", "Home", "End", "Prior", "Next"):
            return None
        if (event.state & 0x4) and event.keysym.lower() in ("c", "a", "insert"):
            return None
        return "break"

    # ---------- 逻辑
    def _write(self, items):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        for text, tag in items:
            self.text.insert("end", text + "\n", tag) if tag else self.text.insert("end", text + "\n")
        self.text.configure(state="disabled")
        self.text.yview_moveto(0.0)

    def _show_welcome(self):
        items = [
            ("进位制转换步骤演示器", "title"),
            ("把十进制数转成别的进制：在上方输入框填一个十进制数，右边点「转换」，或直接按回车。", "note"),
            ("下拉框选的是「要转换成哪种进制」，可选 2 ~ 36 进制。", "note"),
            ("", None),
            ("示例：", "h2"),
            ("26.5，目标 2 进制  →  整数 26 除基取余得 11010，小数 0.5 乘基取整得 .1，结果 11010.1。", "note"),
            ("2026，目标 16 进制  →  逐行除法演示，结果 7EA，并逐位展开验算。", "note"),
            ("1295，目标 36 进制  →  结果 ZZ，可看到 A~Z 表示 10~35 的写法。", "note"),
            ("", None),
            ("小贴士：支持小数和负数；小数除不尽时会自动识别循环节或用省略号收尾。", "note"),
        ]
        self._write(items)

    def convert(self, silent=False):
        raw = self.entry.get()
        target = self._label_to_base(self.base_var.get())
        if not raw.strip():
            if not silent:
                self.status_var.set("输入框还是空的，先写一个十进制数吧。")
                self._write([("还没有输入数字", "title"),
                             ("请在上方输入框里填写要转换的十进制数，例如 26.5、2026、0.375。", "note")])
            return
        try:
            items = build_report(raw, target)
        except ConvertError as err:
            self.status_var.set("这个输入没能转换，请按提示修改后重试。")
            self._write([
                ("无法转换", "title"),
                (str(err), "err"),
                ("", None),
                ("检查要点：", "h2"),
                ("① 输入框里只放十进制数，字符只能是 0~9 和一个小数点。", "note"),
                ("② 一个数里只能有一个小数点，也不能有两个负号。", "note"),
                ("③ 要转换别的进制数，先在下方把它当成十进制改写过来，或换用对应的工具。", "note"),
            ])
            return
        self._write(items)
        self.status_var.set(f"已把十进制「{raw.strip()}」转成 {target} 进制（窗口可拖动改变大小）。")

    def run(self):
        self.entry.focus_set()
        self.root.mainloop()


def main():
    ConverterApp().run()


if __name__ == "__main__":
    main()
