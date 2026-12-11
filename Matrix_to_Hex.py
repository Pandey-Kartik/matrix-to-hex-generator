import tkinter as tk

N, CELL = 8, 50
#encoding
def matrix_to_pbe(m):
    bits = "".join("1" if v else "0" for row in m for v in row)        
    assert len(bits) == 64
    groups = [bits[i:i + 4] for i in range(0, 64, 4)]                  
    digits = "".join(format(int(g, 2), "X") for g in groups)            
    return bits, groups, f"64'h{digits}"                                

def pbe_to_matrix(text):
    h = text.strip().lower().replace("64'h", "").replace("0x", "").replace("_", "")
    if len(h) != 16: raise ValueError("need exactly 16 hex digits")
    bits = format(int(h, 16), "064b")
    return [[int(bits[r * 8 + c]) for c in range(8)] for r in range(8)]

def selftest():                                                        
    z = [[0] * 8 for _ in range(8)]
    def one(r, c): m = [row[:] for row in z]; m[r][c] = 1; return matrix_to_pbe(m)[2]
    assert matrix_to_pbe(z)[2] == "64'h0000000000000000"
    assert one(0, 0) == "64'h8000000000000000"        
    assert one(0, 7) == "64'h0100000000000000"        
    assert one(7, 0) == "64'h0000000000000080"        
    assert one(7, 7) == "64'h0000000000000001"        
    assert matrix_to_pbe([[1] * 8 for _ in range(8)])[2] == "64'hFFFFFFFFFFFFFFFF"
    assert matrix_to_pbe([[1] * 8] + [[0] * 8 for _ in range(7)])[2] == "64'hFF00000000000000"
    m = [[(r * 3 + c * 5) % 2 for c in range(8)] for r in range(8)]
    assert pbe_to_matrix(matrix_to_pbe(m)[2]) == m                     
selftest()

#window
def launch():
    root = tk.Tk(); root.title("8x8 pixel editor -> 64-bit hex")
    cv = tk.Canvas(root, width=N * CELL, height=N * CELL, bg="white", highlightthickness=1)
    cv.grid(row=0, column=0, rowspan=10, padx=8, pady=8)
    grid = [[0] * N for _ in range(N)]; rects = []; last = [None]
    for r in range(N):
        rects.append([cv.create_rectangle(c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL,
                                          fill="white", outline="#bbbbbb") for c in range(N)])
    info = tk.Label(root, text="", justify="left", font=("Courier", 10), anchor="nw", width=50, height=15)
    info.grid(row=0, column=1, columnspan=4, sticky="nw", padx=6, pady=8)
    erase = tk.BooleanVar(value=False)
    status = tk.Label(root, text="Left-drag = draw, right-drag = erase", anchor="w")
    status.grid(row=9, column=1, columnspan=4, sticky="w")

    def refresh():
        for r in range(N):
            for c in range(N):
                cv.itemconfig(rects[r][c], fill="black" if grid[r][c] else "white")
        bits, groups, code = matrix_to_pbe(grid)
        rows = "\n".join(f"  {bits[r*8:(r+1)*8]}   {''.join('#' if ch == '1' else '.' for ch in bits[r*8:(r+1)*8])}"
                         for r in range(8))
        info.config(text=f"Rows (1 = black):\n{rows}\n\n16 groups of 4 bits:\n  " + " ".join(groups[:8]) +
                         "\n  " + " ".join(groups[8:]) + f"\n\nVerilog:\n  {code}")
    def cell(e): return min(max(e.y // CELL, 0), N - 1), min(max(e.x // CELL, 0), N - 1)
    def paint(e, val):
        r, c = cell(e); pts = [(r, c)]
        if last[0] is not None:                                 
            r0, c0 = last[0]; n = max(abs(r - r0), abs(c - c0))
            pts = [(round(r0 + (r - r0) * t / max(n, 1)), round(c0 + (c - c0) * t / max(n, 1))) for t in range(n + 1)]
        for rr, cc in pts: grid[rr][cc] = val
        last[0] = (r, c); refresh()
    def down(e, val): last[0] = None; paint(e, val)
    def val_left(): return 0 if erase.get() else 1
    cv.bind("<Button-1>", lambda e: down(e, val_left()))
    cv.bind("<B1-Motion>", lambda e: paint(e, val_left()))
    for b in (2, 3):                                             
        cv.bind(f"<Button-{b}>", lambda e: down(e, 0))
        cv.bind(f"<B{b}-Motion>", lambda e: paint(e, 0))
    cv.bind("<ButtonRelease>", lambda e: last.__setitem__(0, None))

    def clear():
        for r in range(N): grid[r] = [0] * N
        refresh()
    def invert():
        for r in range(N): grid[r] = [1 - v for v in grid[r]]
        refresh()
    def copy():
        code = matrix_to_pbe(grid)[2]; root.clipboard_clear(); root.clipboard_append(code); root.update()
        status.config(text=f"copied {code}")
    def load():
        try: m = pbe_to_matrix(entry.get())
        except Exception as ex: status.config(text=f"cannot load: {ex}"); return
        for r in range(N): grid[r] = m[r][:]
        refresh(); status.config(text="loaded")

    tk.Checkbutton(root, text="Eraser (for pen without right button)", variable=erase).grid(row=1, column=1, columnspan=4, sticky="w")
    tk.Button(root, text="Clear", command=clear).grid(row=2, column=1, sticky="w")
    tk.Button(root, text="Invert", command=invert).grid(row=2, column=2, sticky="w")
    tk.Button(root, text="Copy hex", command=copy).grid(row=2, column=3, sticky="w")
    tk.Label(root, text="Load hex:").grid(row=3, column=1, sticky="w")
    entry = tk.Entry(root, width=26); entry.grid(row=3, column=2, columnspan=2, sticky="w")
    tk.Button(root, text="Load", command=load).grid(row=3, column=4, sticky="w")
    refresh(); root.mainloop()

def console_editor():
    print("No window available. Type 8 rows of 8 characters ('#' or 1 = black, '.' or 0 = white). Blank first row quits.")
    while True:
        rows = []
        for r in range(8):
            line = input(f"row {r + 1}> ").strip()
            if not line and r == 0: return
            rows.append(line.ljust(8, ".")[:8])
        m = [[1 if ch in "#1xX" else 0 for ch in row] for row in rows]
        print(matrix_to_pbe(m)[2])

try:
    launch()
except tk.TclError as e:
    print("(window not available: %s)" % e); console_editor()
