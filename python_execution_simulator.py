"""
Python Execution Simulator
==========================
An educational tool that demonstrates how a simple Python program is
executed at multiple levels of abstraction:
  1. Python code — step-by-step line highlighting + variable tracking
  2. Pseudo-assembly — LOAD / STORE / ADD / CMP / JMP instructions
  3. Logic gate diagram — AND, OR, XOR, NOT gates via networkx + matplotlib

Requirements:
    pip install matplotlib networkx

Run:
    python python_execution_simulator.py
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
import re
import time
import threading
import networkx as nx
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.patheffects as pe


# ─────────────────────────────────────────────
#  PARSER MODULE  Python → pseudo-assembly
# ─────────────────────────────────────────────

def op_to_asm(op: str) -> str:
    return {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV"}.get(op, "ADD")

def cmp_flag(op: str) -> str:
    return {">": "GT", "<": "LT", "==": "EQ", ">=": "GEQ", "<=": "LEQ", "!=": "NEQ"}.get(op, "EQ")

def parse_code(source: str) -> list[dict]:
    """Parse simple Python into a list of step dicts."""
    steps = []
    lines = [l.rstrip() for l in source.splitlines()]
    for i, raw in enumerate(lines):
        line = raw.strip()
        if not line or line.startswith("#"):
            steps.append({"line_idx": i, "raw": raw, "line": line,
                          "type": "comment", "asm": [f"; {line}"], "gate": None})
            continue

        # arithmetic assignment:  lhs = a op b
        m = re.match(r'^(\w+)\s*=\s*(\w+)\s*([+\-*/])\s*(\w+)$', line)
        if m:
            lhs, a, op, b = m.groups()
            asm = [f"LOAD  R0, [{a}]",
                   f"LOAD  R1, [{b}]",
                   f"{op_to_asm(op):<5} R2, R0, R1",
                   f"STORE R2, [{lhs}]"]
            steps.append({"line_idx": i, "raw": raw, "line": line,
                          "type": "arith", "lhs": lhs, "a": a, "op": op, "b": b,
                          "asm": asm, "gate": {"kind": "arith", "op": op, "a": a, "b": b}})
            continue

        # comparison assignment:  lhs = a cmp b
        m = re.match(r'^(\w+)\s*=\s*(\w+)\s*(>|<|==|>=|<=|!=)\s*(\w+)$', line)
        if m:
            lhs, a, op, b = m.groups()
            asm = [f"LOAD  R0, [{a}]",
                   f"LOAD  R1, [{b}]",
                   f"CMP   R0, R1",
                   f"SET   R2, {cmp_flag(op)}",
                   f"STORE R2, [{lhs}]"]
            steps.append({"line_idx": i, "raw": raw, "line": line,
                          "type": "cmp", "lhs": lhs, "a": a, "op": op, "b": b,
                          "asm": asm, "gate": {"kind": "cmp", "op": op, "a": a, "b": b}})
            continue

        # literal assignment:  lhs = number
        m = re.match(r'^(\w+)\s*=\s*(-?\d+(?:\.\d+)?)$', line)
        if m:
            lhs, val = m.groups()
            val = float(val)
            asm = [f"LOAD  R0, #{val:g}", f"STORE R0, [{lhs}]"]
            steps.append({"line_idx": i, "raw": raw, "line": line,
                          "type": "assign", "lhs": lhs, "val": val,
                          "asm": asm, "gate": None})
            continue

        # if statement
        m = re.match(r'^if\s+(.+):$', line)
        if m:
            cond = m.group(1).strip()
            asm = [f"LOAD  R0, [{cond}]", "CMP   R0, #1", f"JNE   skip_block_{i}"]
            steps.append({"line_idx": i, "raw": raw, "line": line,
                          "type": "if", "cond": cond,
                          "asm": asm, "gate": None})
            continue

        # print / other
        asm = [f"; {line}  (not simulated)"]
        steps.append({"line_idx": i, "raw": raw, "line": line,
                      "type": "other", "asm": asm, "gate": None})

    return steps


# ─────────────────────────────────────────────
#  EXECUTION ENGINE
# ─────────────────────────────────────────────

def resolve(name: str, env: dict):
    try:
        return float(name)
    except ValueError:
        return env.get(name, 0)

def execute_step(step: dict, env: dict):
    """Return the new value for lhs (or None)."""
    t = step["type"]
    if t == "assign":
        return step["val"]
    if t == "arith":
        a, b, op = resolve(step["a"], env), resolve(step["b"], env), step["op"]
        if op == "+": return a + b
        if op == "-": return a - b
        if op == "*": return a * b
        if op == "/" and b != 0: return a / b
        return 0
    if t == "cmp":
        a, b, op = resolve(step["a"], env), resolve(step["b"], env), step["op"]
        return int(eval(f"{a} {op} {b}"))
    return None


# ─────────────────────────────────────────────
#  LOGIC GATE SIMULATOR
# ─────────────────────────────────────────────

def build_adder_graph(a_int: int, b_int: int, bits: int = 4):
    """Build a NetworkX graph representing a ripple-carry adder."""
    G = nx.DiGraph()
    carries = [0]
    sums = []
    for i in range(bits):
        ai = (a_int >> i) & 1
        bi = (b_int >> i) & 1
        cin = carries[i]
        s = ai ^ bi ^ cin
        cout = (ai & bi) | (bi & cin) | (ai & cin)
        sums.append(s)
        carries.append(cout)

    # nodes per bit: XOR1, XOR2, AND1, AND2, OR
    pos = {}
    signals = {}  # node → signal value (0 or 1)
    for i in range(bits):
        ai = (a_int >> i) & 1
        bi = (b_int >> i) & 1
        cin = carries[i]
        x_base = i * 2.5

        n_xor1 = f"XOR1_{i}"
        n_xor2 = f"XOR2_{i}"
        n_and1 = f"AND1_{i}"
        n_and2 = f"AND2_{i}"
        n_or   = f"OR_{i}"
        n_sum  = f"S{i}"
        n_cout = f"Cout_{i}"

        G.add_node(n_xor1, label="XOR", gate=True)
        G.add_node(n_xor2, label="XOR", gate=True)
        G.add_node(n_and1, label="AND", gate=True)
        G.add_node(n_and2, label="AND", gate=True)
        G.add_node(n_or,   label="OR",  gate=True)
        G.add_node(n_sum,  label=f"S{i}={sums[i]}", gate=False)
        G.add_node(n_cout, label=f"C{i+1}={carries[i+1]}", gate=False)

        pos[n_xor1] = (x_base,       3)
        pos[n_xor2] = (x_base,       2)
        pos[n_and1] = (x_base + 0.9, 3)
        pos[n_and2] = (x_base + 0.9, 2)
        pos[n_or]   = (x_base + 1.6, 2.5)
        pos[n_sum]  = (x_base,       1)
        pos[n_cout] = (x_base + 1.6, 1.5)

        xor1_out = ai ^ bi
        signals[n_xor1] = xor1_out
        signals[n_xor2] = xor1_out ^ cin
        signals[n_and1] = ai & bi
        signals[n_and2] = xor1_out & cin
        signals[n_or]   = (ai & bi) | (xor1_out & cin)
        signals[n_sum]  = sums[i]
        signals[n_cout] = carries[i+1]

        G.add_edge(n_xor1, n_xor2)
        G.add_edge(n_xor2, n_sum)
        G.add_edge(n_and1, n_or)
        G.add_edge(n_and2, n_or)
        G.add_edge(n_or,   n_cout)

    return G, pos, signals, sums, carries


def build_cmp_graph(a_val, b_val, op: str, result: int):
    """Simple comparator graph: SUB → SIGN/ZERO → logic → result."""
    G = nx.DiGraph()
    diff = a_val - b_val
    sign = int(diff < 0)
    zero = int(diff == 0)

    nodes = {
        "SUB":    {"label": f"SUB\n{a_val}-{b_val}={diff:+g}", "gate": True},
        "SIGN":   {"label": f"SIGN\n={sign}",                  "gate": True},
        "ZERO":   {"label": f"ZERO\n={zero}",                  "gate": True},
        "LOGIC":  {"label": f"LOGIC\n({op})",                  "gate": True},
        "RESULT": {"label": f"OUT={result}",                   "gate": False},
    }
    for n, d in nodes.items():
        G.add_node(n, **d)
    G.add_edge("SUB",  "SIGN")
    G.add_edge("SUB",  "ZERO")
    G.add_edge("SIGN", "LOGIC")
    G.add_edge("ZERO", "LOGIC")
    G.add_edge("LOGIC","RESULT")

    pos = {"SUB": (1, 3), "SIGN": (0.3, 2), "ZERO": (1.7, 2),
           "LOGIC": (1, 1), "RESULT": (1, 0)}
    signals = {"SUB": 1, "SIGN": sign, "ZERO": zero, "LOGIC": result, "RESULT": result}
    return G, pos, signals


# ─────────────────────────────────────────────
#  VISUALIZATION MODULE  (Tkinter GUI)
# ─────────────────────────────────────────────

FONT_CODE  = ("Courier New", 10)
FONT_LABEL = ("Segoe UI",    9)
FONT_HEAD  = ("Segoe UI",    10, "bold")
COLOR_BG   = "#1e1e2e"
COLOR_PANEL= "#2a2a3e"
COLOR_HIGH = "#f9c74f"
COLOR_HIGH_BG = "#3d3520"
COLOR_ACTIVE_ASM = "#80ffea"
COLOR_DIM  = "#888"
COLOR_FG   = "#cdd6f4"
COLOR_VAR  = "#89b4fa"
COLOR_GREEN= "#a6e3a1"
COLOR_RED  = "#f38ba8"


class SimulatorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Python Execution Simulator")
        self.configure(bg=COLOR_BG)
        self.geometry("1300x800")
        self.resizable(True, True)

        self.steps: list[dict] = []
        self.step_idx: int = 0
        self.env: dict = {}
        self.auto_running = False
        self._auto_thread = None

        self._build_ui()

    # ── UI construction ──────────────────────

    def _build_ui(self):
        # ── Top bar ──
        top = tk.Frame(self, bg=COLOR_BG, pady=6, padx=10)
        top.pack(fill="x")

        tk.Label(top, text="Python Execution Simulator", bg=COLOR_BG,
                 fg=COLOR_FG, font=("Segoe UI", 14, "bold")).pack(side="left")

        btn_frame = tk.Frame(top, bg=COLOR_BG)
        btn_frame.pack(side="right")
        self._btn_run   = self._make_btn(btn_frame, "▶ Run",   self.start_sim, "#89b4fa", "#1e1e2e")
        self._btn_step  = self._make_btn(btn_frame, "Step →",  self.step_sim,  "#a6e3a1", "#1e1e2e", state="disabled")
        self._btn_auto  = self._make_btn(btn_frame, "Auto ▶▶", self.toggle_auto,"#cba6f7","#1e1e2e", state="disabled")
        self._btn_reset = self._make_btn(btn_frame, "↺ Reset", self.reset_sim, "#313244", COLOR_FG)

        # ── Code input ──
        inp_frame = tk.Frame(self, bg=COLOR_BG, padx=10)
        inp_frame.pack(fill="x")
        tk.Label(inp_frame, text="Code Input:", bg=COLOR_BG, fg=COLOR_DIM,
                 font=FONT_LABEL).pack(anchor="w")
        self.code_input = scrolledtext.ScrolledText(
            inp_frame, height=5, font=FONT_CODE, bg=COLOR_PANEL, fg=COLOR_FG,
            insertbackground=COLOR_FG, relief="flat", bd=0, wrap="none")
        self.code_input.pack(fill="x", pady=(2, 6))
        self.code_input.insert("1.0", "a = 5\nb = 3\nc = a + b\nd = c > 6\ne = a * b")

        # ── Status bar ──
        self._status_var = tk.StringVar(value="Enter code above and click ▶ Run")
        tk.Label(self, textvariable=self._status_var, bg=COLOR_BG, fg=COLOR_DIM,
                 font=FONT_LABEL, anchor="w", padx=10).pack(fill="x")

        # ── Three panels ──
        panels = tk.Frame(self, bg=COLOR_BG)
        panels.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        panels.columnconfigure(0, weight=1, minsize=280)
        panels.columnconfigure(1, weight=1, minsize=280)
        panels.columnconfigure(2, weight=2, minsize=380)
        panels.rowconfigure(0, weight=1)

        self._py_panel  = self._make_panel(panels, "① Python Execution", col=0)
        self._asm_panel = self._make_panel(panels, "② Pseudo-Assembly",  col=1)
        self._gate_frame= self._make_panel(panels, "③ Logic Gate Diagram",col=2, return_frame=True)

        # Python panel internals
        self._py_text = self._code_text(self._py_panel)
        tk.Label(self._py_panel, text="Variables", bg=COLOR_PANEL, fg=COLOR_DIM,
                 font=FONT_LABEL, anchor="w").pack(fill="x", padx=6, pady=(4,0))
        self._var_text = tk.Text(self._py_panel, height=6, font=FONT_CODE,
                                 bg=COLOR_PANEL, fg=COLOR_VAR, relief="flat", bd=0)
        self._var_text.pack(fill="x", padx=6, pady=(0,4))

        # Assembly panel internals
        self._asm_text = self._code_text(self._asm_panel)

        # Gate panel: embed matplotlib figure
        self._fig, self._ax = plt.subplots(figsize=(5, 4))
        self._fig.patch.set_facecolor("#1e1e2e")
        self._ax.set_facecolor("#1e1e2e")
        self._gate_canvas = FigureCanvasTkAgg(self._fig, master=self._gate_frame)
        self._gate_canvas.get_tk_widget().pack(fill="both", expand=True)
        self._draw_gate_placeholder()

    def _make_panel(self, parent, title, col, return_frame=False):
        outer = tk.Frame(parent, bg=COLOR_PANEL, bd=0, relief="flat")
        outer.grid(row=0, column=col, sticky="nsew", padx=(0, 6 if col < 2 else 0))
        tk.Label(outer, text=title, bg="#313244", fg=COLOR_FG,
                 font=FONT_HEAD, anchor="w", padx=8, pady=5).pack(fill="x")
        if return_frame:
            return outer
        inner = tk.Frame(outer, bg=COLOR_PANEL)
        inner.pack(fill="both", expand=True)
        return inner

    def _code_text(self, parent):
        t = scrolledtext.ScrolledText(parent, font=FONT_CODE, bg=COLOR_PANEL, fg=COLOR_FG,
                                      relief="flat", bd=0, wrap="none", state="disabled")
        t.pack(fill="both", expand=True, padx=6, pady=4)
        t.tag_config("active",   background=COLOR_HIGH_BG, foreground=COLOR_HIGH)
        t.tag_config("executed", foreground="#555577")
        t.tag_config("op",       foreground="#89dceb")
        t.tag_config("reg",      foreground="#f38ba8")
        t.tag_config("val",      foreground="#a6e3a1")
        return t

    def _make_btn(self, parent, text, cmd, bg, fg, state="normal"):
        b = tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg,
                      font=FONT_LABEL, relief="flat", bd=0,
                      padx=10, pady=4, cursor="hand2", state=state,
                      activebackground=bg, activeforeground=fg)
        b.pack(side="left", padx=3)
        return b

    # ── Simulation control ────────────────────

    def start_sim(self):
        self.reset_sim(clear_input=False)
        source = self.code_input.get("1.0", "end").rstrip()
        self.steps = parse_code(source)
        if not self.steps:
            self._status("No parseable lines.")
            return
        self._render_py_panel()
        self._render_asm_panel()
        self._btn_step.config(state="normal")
        self._btn_auto.config(state="normal")
        self._status(f"Ready — {len(self.steps)} step(s). Click 'Step →' or 'Auto ▶▶'")

    def step_sim(self):
        if self.step_idx >= len(self.steps):
            self._status("✓ Execution complete.")
            self._btn_step.config(state="disabled")
            self._btn_auto.config(state="disabled")
            return
        self._execute_current_step()

    def toggle_auto(self):
        if self.auto_running:
            self.auto_running = False
            self._btn_auto.config(text="Auto ▶▶")
            self._btn_step.config(state="normal")
        else:
            self.auto_running = True
            self._btn_auto.config(text="■ Stop")
            self._btn_step.config(state="disabled")
            self._auto_thread = threading.Thread(target=self._auto_run, daemon=True)
            self._auto_thread.start()

    def _auto_run(self):
        while self.auto_running and self.step_idx < len(self.steps):
            self.after(0, self._execute_current_step)
            time.sleep(0.9)
        self.auto_running = False
        self.after(0, lambda: self._btn_auto.config(text="Auto ▶▶"))
        self.after(0, lambda: self._btn_step.config(state="normal"))

    def reset_sim(self, clear_input=True):
        self.auto_running = False
        self.steps = []
        self.step_idx = 0
        self.env = {}
        self._clear_text(self._py_text)
        self._clear_text(self._asm_text)
        self._clear_text(self._var_text)
        self._draw_gate_placeholder()
        self._btn_step.config(state="disabled")
        self._btn_auto.config(state="disabled")
        self._status("Enter code above and click ▶ Run")

    def _execute_current_step(self):
        if self.step_idx >= len(self.steps):
            return
        step = self.steps[self.step_idx]

        # Highlight python line
        self._highlight_py_line(step["line_idx"])

        # Execute
        result = execute_step(step, self.env)
        if result is not None and step.get("lhs"):
            self.env[step["lhs"]] = result
        self._update_var_table()

        # Highlight asm
        self._highlight_asm_group(self.step_idx)

        # Gate diagram
        if step.get("gate"):
            g = step["gate"]
            a_val = resolve(g["a"], self.env) if "a" in g else 0
            b_val = resolve(g["b"], self.env) if "b" in g else 0
            if g["kind"] == "arith":
                self._draw_adder(int(abs(a_val)) & 0xFF, int(abs(b_val)) & 0xFF, g["op"], result)
            elif g["kind"] == "cmp":
                self._draw_cmp(a_val, b_val, g["op"], int(result or 0))
        else:
            self._draw_gate_placeholder(msg=f"No gate sim for: {step['line']}")

        self._status(f"Step {self.step_idx + 1}/{len(self.steps)}: {step['line']}")
        self.step_idx += 1
        if self.step_idx >= len(self.steps):
            self._btn_step.config(state="disabled")
            self._status("✓ Execution complete.")

    # ── Panel renderers ───────────────────────

    def _render_py_panel(self):
        self._clear_text(self._py_text)
        self._py_text.config(state="normal")
        for step in self.steps:
            self._py_text.insert("end", step["raw"] + "\n")
        self._py_text.config(state="disabled")

    def _render_asm_panel(self):
        self._clear_text(self._asm_text)
        self._asm_text.config(state="normal")
        for step in self.steps:
            for line in step["asm"]:
                # Colorize
                parts = line.split(None, 1)
                if parts and not parts[0].startswith(";"):
                    self._asm_text.insert("end", parts[0], "op")
                    if len(parts) > 1:
                        rest = parts[1]
                        # highlight registers and immediates
                        for tok in re.split(r'(\[.*?\]|#[\d.+-]+)', rest):
                            if re.match(r'\[.*\]', tok):
                                self._asm_text.insert("end", tok, "reg")
                            elif tok.startswith("#"):
                                self._asm_text.insert("end", tok, "val")
                            else:
                                self._asm_text.insert("end", tok)
                else:
                    self._asm_text.insert("end", line, "executed")
                self._asm_text.insert("end", "\n")
            self._asm_text.insert("end", "\n")
        self._asm_text.config(state="disabled")

    def _highlight_py_line(self, line_idx: int):
        self._py_text.config(state="normal")
        self._py_text.tag_remove("active", "1.0", "end")
        for i in range(line_idx):
            self._py_text.tag_add("executed", f"{i+1}.0", f"{i+1}.end")
        self._py_text.tag_add("active", f"{line_idx+1}.0", f"{line_idx+1}.end")
        self._py_text.see(f"{line_idx+1}.0")
        self._py_text.config(state="disabled")

    def _highlight_asm_group(self, step_idx: int):
        self._asm_text.config(state="normal")
        self._asm_text.tag_remove("active", "1.0", "end")
        # Count lines before this group
        row = 1
        for si, step in enumerate(self.steps):
            n = len(step["asm"])
            if si == step_idx:
                for r in range(n):
                    self._asm_text.tag_add("active", f"{row+r}.0", f"{row+r}.end")
                self._asm_text.see(f"{row}.0")
                break
            row += n + 1  # +1 for blank line between groups
        self._asm_text.config(state="disabled")

    def _update_var_table(self):
        self._var_text.config(state="normal")
        self._var_text.delete("1.0", "end")
        if not self.env:
            self._var_text.insert("end", "  (no variables yet)")
        for k, v in self.env.items():
            val_str = str(bool(v)) if isinstance(v, int) and v in (0, 1) and k in [
                s.get("lhs","") for s in self.steps if s["type"] == "cmp"] else f"{v:g}"
            self._var_text.insert("end", f"  {k:<8} = {val_str}\n")
        self._var_text.config(state="disabled")

    # ── Gate diagram drawing ──────────────────

    def _clear_gate(self):
        self._ax.cla()
        self._ax.set_facecolor("#1e1e2e")
        self._ax.axis("off")

    def _draw_gate_placeholder(self, msg="Execute arithmetic/comparison to see gate simulation"):
        self._clear_gate()
        self._ax.text(0.5, 0.5, msg, ha="center", va="center",
                      color="#555577", fontsize=9, transform=self._ax.transAxes,
                      wrap=True)
        self._fig.tight_layout()
        self._gate_canvas.draw()

    def _draw_adder(self, a: int, b: int, op: str, result):
        bits = 4
        G, pos, signals, sums, carries = build_adder_graph(a & 0xF, b & 0xF, bits)
        self._clear_gate()
        ax = self._ax

        node_colors = []
        node_labels = {}
        for node in G.nodes():
            data = G.nodes[node]
            sig  = signals.get(node, 0)
            label = data.get("label", node)
            node_labels[node] = label
            if data.get("gate"):
                node_colors.append("#1D9E75" if sig else "#313244")
            else:
                node_colors.append("#f9c74f" if sig else "#45475a")

        nx.draw_networkx(G, pos=pos, ax=ax,
                         labels=node_labels,
                         node_color=node_colors,
                         node_size=900,
                         font_size=6,
                         font_color="#cdd6f4",
                         edge_color="#89b4fa",
                         arrows=True,
                         arrowsize=12,
                         width=1.2)

        title = f"{a} {op} {b} = {int(result):g}  |  Binary: {int(abs(a))&0xF:04b} {op} {int(abs(b))&0xF:04b} = {int(abs(result))&0xFF:04b}"
        ax.set_title(title, color=COLOR_FG, fontsize=8, pad=6)

        # Legend
        hi = mpatches.Patch(color="#1D9E75", label="Gate HIGH (1)")
        lo = mpatches.Patch(color="#313244", label="Gate LOW  (0)")
        out= mpatches.Patch(color="#f9c74f", label="Output bit")
        ax.legend(handles=[hi, lo, out], loc="lower right",
                  fontsize=6, facecolor="#2a2a3e", labelcolor=COLOR_FG,
                  framealpha=0.8, edgecolor="#45475a")

        self._fig.tight_layout()
        self._gate_canvas.draw()

    def _draw_cmp(self, a_val, b_val, op: str, result: int):
        G, pos, signals = build_cmp_graph(a_val, b_val, op, result)
        self._clear_gate()
        ax = self._ax

        node_colors = []
        node_labels = {}
        for node in G.nodes():
            data  = G.nodes[node]
            sig   = signals.get(node, 0)
            node_labels[node] = data.get("label", node)
            if not data.get("gate"):
                node_colors.append("#f9c74f" if result else "#f38ba8")
            else:
                node_colors.append("#89b4fa" if sig else "#313244")

        nx.draw_networkx(G, pos=pos, ax=ax,
                         labels=node_labels,
                         node_color=node_colors,
                         node_size=2200,
                         font_size=7,
                         font_color="#1e1e2e",
                         edge_color="#cba6f7",
                         arrows=True,
                         arrowsize=14,
                         width=1.5)

        title = f"Comparator: {a_val:g} {op} {b_val:g}  →  {'TRUE' if result else 'FALSE'}"
        ax.set_title(title, color=COLOR_FG, fontsize=8, pad=6)

        hi = mpatches.Patch(color="#89b4fa", label="Signal active")
        lo = mpatches.Patch(color="#313244", label="Signal inactive")
        rs = mpatches.Patch(color="#f9c74f" if result else "#f38ba8",
                            label="TRUE" if result else "FALSE")
        ax.legend(handles=[hi, lo, rs], loc="lower right",
                  fontsize=6, facecolor="#2a2a3e", labelcolor=COLOR_FG,
                  framealpha=0.8, edgecolor="#45475a")

        self._fig.tight_layout()
        self._gate_canvas.draw()

    # ── Helpers ───────────────────────────────

    def _clear_text(self, widget):
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.config(state="disabled")

    def _status(self, msg: str):
        self._status_var.set(msg)


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    app = SimulatorApp()
    app.mainloop()