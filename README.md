# 🧠 Py Logic Simulator

An educational simulation tool that demonstrates how a simple Python program is executed across multiple layers of abstraction — from high-level Python code to pseudo-assembly instructions and down to logic gate operations.

---

## 🚀 Overview

This project helps visualize how code works internally by breaking execution into three levels:

1. **Python Execution Layer**

   * Step-by-step execution of Python code
   * Tracks variable state changes

2. **Pseudo-Assembly Layer**

   * Converts Python into simplified assembly-like instructions
   * Shows operations like `LOAD`, `STORE`, `ADD`, `CMP`, `JMP`

3. **Logic Gate Layer**

   * Demonstrates how operations are implemented using basic logic gates
   * Includes AND, OR, NOT, XOR
   * Simulates binary addition using half-adder / full-adder concepts

---

## 🎯 Features

* 📌 Step-by-step code execution
* 📌 Python → Assembly translation
* 📌 Gate-level simulation of operations
* 📌 Visual diagrams for logic circuits
* 📌 Beginner-friendly educational design

---

## 🖥️ Demo Example

### Input Python Code:

```python
a = 1
b = 1
c = a + b
```

### Output Flow:

* Python Execution:

  * `a = 1`
  * `b = 1`
  * `c = 2`

* Pseudo Assembly:

```
LOAD a, 1
LOAD b, 1
ADD a, b -> c
```

* Logic Gates:

  * Binary addition using XOR (sum) and AND (carry)

---

## 🏗️ Project Structure

```
py-logic-simulator/
│
├── main.py                # Entry point
├── parser/
│   └── python_parser.py   # Converts Python → pseudo assembly
│
├── engine/
│   └── executor.py        # Step-by-step execution engine
│
├── logic/
│   └── gates.py           # AND, OR, NOT, XOR implementations
│
├── visualization/
│   └── graph.py           # Logic circuit visualization
│
└── ui/
    └── app.py             # GUI (Tkinter / Streamlit)
```

---

## ⚙️ Installation

```bash
git clone https://github.com/your-username/py-logic-simulator.git
cd py-logic-simulator
pip install -r requirements.txt
```

---

## 📦 Requirements

* Python 3.8+
* matplotlib
* networkx
* streamlit (or tkinter)

Install manually if needed:

```bash
pip install matplotlib networkx streamlit
```

---

## ▶️ Running the Project

### Option 1: CLI

```bash
python main.py
```

### Option 2: Streamlit UI

```bash
streamlit run ui/app.py
```

---

## 🧩 How It Works

### 🔹 Python Layer

Reads and executes code line-by-line using a custom interpreter.

### 🔹 Assembly Layer

Transforms code into simplified instructions like:

* LOAD
* STORE
* ADD
* COMPARE

### 🔹 Logic Gate Layer

Simulates binary operations:

* XOR → Sum
* AND → Carry
* OR → Merge signals

---

## 📚 Educational Concepts Covered

* Binary arithmetic
* Logic gates (AND, OR, XOR, NOT)
* Assembly basics
* Code execution flow
* Abstraction layers in computing

---

## 🔮 Future Improvements

* Full Python parser (AST-based)
* Support for loops and conditionals
* Real-time animation of circuits
* Web-based interactive UI
* Export execution traces

---

## 🤝 Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.


---

## ⭐ Inspiration

This project is inspired by how computers execute instructions at the hardware level and aims to make those concepts intuitive for learners.

---

## 👨‍💻 Author

Aniket VS

---
