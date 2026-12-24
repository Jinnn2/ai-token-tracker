"""Token Tracker desktop bar: a small always-on-top strip showing token usage and cost.

Standard library only (tkinter + ctypes). Reads /api/summary from the local tracker
server and starts the server if it isn't running.

  Left click   cycle 今日 / 近7天 / 累计
  Double click open the full dashboard
  Drag         move (drop it on an empty part of the taskbar if you like)
  Right click  menu: period, currency, autostart, exit
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
import urllib.request
import winreg

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
API = 'http://127.0.0.1:8765'
REFRESH_MS = 10000
SETTINGS_PATH = os.path.join(os.environ.get('LOCALAPPDATA', BASE_DIR), 'AntigravityTokenTracker', 'widget.json')
STARTUP_VBS = os.path.join(os.environ.get('APPDATA', ''), r'Microsoft\Windows\Start Menu\Programs\Startup', 'TokenTrackerWidget.vbs')

PERIODS = [('today', '今日'), ('d7', '近7天'), ('all', '累计')]

THEMES = {
    'dark': {'bg': '#1b1e25', 'border': '#2e333d', 'text': '#eceef3', 'muted': '#8b919d', 'money': '#3ccf91'},
    'light': {'bg': '#fafbfc', 'border': '#d5d9e0', 'text': '#141821', 'muted': '#6b7180', 'money': '#13804c'},
}
STATUS_COLORS = {'ok': '#3ccf91', 'loading': '#f0b44c', 'error': '#f06b7e'}

FONT = 'Microsoft YaHei UI'

user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

CREATE_NO_WINDOW = 0x08000000
HWND_TOPMOST = -1
SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE = 0x0001, 0x0002, 0x0010


class MONITORINFO(ctypes.Structure):
    _fields_ = [('cbSize', wt.DWORD), ('rcMonitor', wt.RECT), ('rcWork', wt.RECT), ('dwFlags', wt.DWORD)]


def system_theme():
    """Match the taskbar: Windows stores its color mode separately from apps."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as k:
            return 'light' if winreg.QueryValueEx(k, 'SystemUsesLightTheme')[0] else 'dark'
    except OSError:
        return 'dark'


def fmt_tokens(n):
    if n >= 100_000_000:
        return f'{n / 100_000_000:.2f}亿'
    if n >= 1_000_000:
        return f'{n / 10_000:.0f}万'
    if n >= 10_000:
        return f'{n / 10_000:.1f}万'
    return f'{n:,}'


def fmt_money(value, currency):
    prefix = '¥' if currency == 'CNY' else '$'
    return f'{prefix}{value:,.0f}' if value >= 10_000 else f'{prefix}{value:,.2f}'


def colorref(hex_color):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return r | (g << 8) | (b << 16)


def fetch_json(path, timeout):
    with urllib.request.urlopen(API + path, timeout=timeout) as resp:
        return json.loads(resp.read().decode('utf-8'))


class TokenBar:
    def __init__(self):
        self.settings = self.load_settings()
        self.theme = THEMES[system_theme()]
        self.data = None
        self.status = 'loading'
        self.server_started = False
        self.fetching = False
        self.results = queue.Queue()
        self.drag = None
        self.click_job = None
        self.hidden_for_fullscreen = False

        self.root = tk.Tk()
        self.root.withdraw()
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        self.root.configure(bg=self.theme['bg'])

        self.build()
        self.build_menu()
        self.root.update_idletasks()
        self.hwnd = user32.GetParent(self.root.winfo_id())
        self.apply_window_style()
        self.place_initial()
        self.root.deiconify()

        self.render()
        self.refresh()
        self.root.after(200, self.poll_results)
        self.root.after(2000, self.keep_on_top)

    # ---------- UI ----------
    def build(self):
        t = self.theme
        self.frame = tk.Frame(self.root, bg=t['bg'], padx=12, pady=6)
        self.frame.pack()

        self.dot = tk.Canvas(self.frame, width=8, height=8, bg=t['bg'], highlightthickness=0)
        self.dot_item = self.dot.create_oval(1, 1, 7, 7, fill=STATUS_COLORS['loading'], outline='')
        self.dot.pack(side='left', padx=(0, 8))

        self.period_lbl = tk.Label(self.frame, font=(FONT, 9), fg=t['muted'], bg=t['bg'])
        self.period_lbl.pack(side='left', padx=(0, 8))

        self.tokens_lbl = tk.Label(self.frame, font=(FONT, 11, 'bold'), fg=t['text'], bg=t['bg'])
        self.tokens_lbl.pack(side='left')
        self.unit_lbl = tk.Label(self.frame, text='tokens', font=(FONT, 8), fg=t['muted'], bg=t['bg'])
        self.unit_lbl.pack(side='left', padx=(4, 0), pady=(2, 0))

        self.sep = tk.Frame(self.frame, width=1, height=14, bg=t['border'])
        self.sep.pack(side='left', padx=10)

        self.cost_lbl = tk.Label(self.frame, font=(FONT, 11, 'bold'), fg=t['money'], bg=t['bg'])
        self.cost_lbl.pack(side='left')

        for w in (self.root, self.frame, self.dot, self.period_lbl, self.tokens_lbl, self.unit_lbl, self.sep, self.cost_lbl):
            w.bind('<ButtonPress-1>', self.on_press)
            w.bind('<B1-Motion>', self.on_drag)
            w.bind('<ButtonRelease-1>', self.on_release)
            w.bind('<Double-Button-1>', self.on_double)
            w.bind('<Button-3>', self.on_menu)

    def build_menu(self):
        self.period_var = tk.StringVar(value=self.settings['period'])
        self.currency_var = tk.StringVar(value=self.settings['currency'])
        self.autostart_var = tk.BooleanVar(value=os.path.exists(STARTUP_VBS))
        self.hide_fs_var = tk.BooleanVar(value=self.settings['hide_fullscreen'])

        m = tk.Menu(self.root, tearoff=0)
        for key, label in PERIODS:
            m.add_radiobutton(label=label, value=key, variable=self.period_var, command=self.on_period_menu)
        m.add_separator()
        m.add_radiobutton(label='人民币 ¥', value='CNY', variable=self.currency_var, command=self.on_currency)
        m.add_radiobutton(label='美元 $', value='USD', variable=self.currency_var, command=self.on_currency)
        m.add_separator()
        m.add_command(label='立即刷新', command=self.refresh)
        m.add_command(label='打开完整看板', command=self.open_dashboard)
        m.add_separator()
        m.add_checkbutton(label='开机自动启动', variable=self.autostart_var, command=self.on_autostart)
        m.add_checkbutton(label='全屏应用时隐藏', variable=self.hide_fs_var, command=self.on_hide_fs)
        m.add_command(label='移回右下角', command=self.reset_position)
        m.add_separator()
        m.add_command(label='退出', command=self.root.destroy)
        self.menu = m

    def render(self):
        old_width = self.root.winfo_width()
        old_right = self.root.winfo_x() + old_width
        period = self.settings['period']
        self.period_lbl.config(text=dict(PERIODS)[period])
        if self.data:
            d = self.data[period]
            cost = d['cost_cny'] if self.settings['currency'] == 'CNY' else d['cost_usd']
            self.tokens_lbl.config(text=fmt_tokens(d['tokens']))
            self.cost_lbl.config(text=fmt_money(cost, self.settings['currency']))
        else:
            self.tokens_lbl.config(text='—')
            self.cost_lbl.config(text='启动中…' if self.status == 'loading' else '未连接')
        self.dot.itemconfig(self.dot_item, fill=STATUS_COLORS[self.status])

        # Size to content but keep the right edge put, so it grows away from the screen edge
        self.root.update_idletasks()
        new_width = self.root.winfo_reqwidth()
        if old_width > 1 and new_width != old_width:
            self.root.geometry(f'+{old_right - new_width}+{self.root.winfo_y()}')

    def apply_window_style(self):
        # Native rounded corners + border on Windows 11 (silently ignored on Windows 10)
        corner = ctypes.c_int(2)  # DWMWCP_ROUND
        dwmapi.DwmSetWindowAttribute(self.hwnd, 33, ctypes.byref(corner), 4)
        border = ctypes.c_uint(colorref(self.theme['border']))
        dwmapi.DwmSetWindowAttribute(self.hwnd, 34, ctypes.byref(border), 4)
        # Tool window: no taskbar button, not in Alt+Tab
        GWL_EXSTYLE, WS_EX_TOOLWINDOW, WS_EX_APPWINDOW = -20, 0x80, 0x40000
        style = user32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(self.hwnd, GWL_EXSTYLE, (style | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW)

    # ---------- Position ----------
    def work_area(self):
        rect = wt.RECT()
        user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)  # SPI_GETWORKAREA
        return rect

    def default_position(self):
        wa = self.work_area()
        w, h = self.root.winfo_reqwidth(), self.root.winfo_reqheight()
        return wa.right - w - 12, wa.bottom - h - 12

    def place_initial(self):
        # Position is stored as the right edge because the bar's width follows its content
        right, y = self.settings.get('right'), self.settings.get('y')
        vx, vy = user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)  # virtual screen origin
        vw, vh = user32.GetSystemMetrics(78), user32.GetSystemMetrics(79)
        if right is None or y is None or not (vx + 40 < right <= vx + vw and vy <= y < vy + vh - 20):
            x, y = self.default_position()  # first run, or the saved monitor is gone
        else:
            x = right - self.root.winfo_reqwidth()
        self.root.geometry(f'+{x}+{y}')

    def save_position(self):
        self.settings.update(right=self.root.winfo_x() + self.root.winfo_width(), y=self.root.winfo_y())
        self.save_settings()

    def reset_position(self):
        x, y = self.default_position()
        self.root.geometry(f'+{x}+{y}')
        self.root.update_idletasks()
        self.save_position()

    def keep_on_top(self):
        # The taskbar is topmost too; re-assert so the bar stays visible when dropped on it
        if self.hide_fs_var.get() and self.foreground_is_fullscreen():
            if not self.hidden_for_fullscreen:
                self.root.withdraw()
                self.hidden_for_fullscreen = True
        else:
            if self.hidden_for_fullscreen:
                self.root.deiconify()
                self.hidden_for_fullscreen = False
            user32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
        self.root.after(2000, self.keep_on_top)

    def foreground_is_fullscreen(self):
        fg = user32.GetForegroundWindow()
        if not fg or fg == self.hwnd:
            return False
        cls = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(fg, cls, 64)
        if cls.value in ('Progman', 'WorkerW', 'Shell_TrayWnd', 'Shell_SecondaryTrayWnd'):
            return False
        rect = wt.RECT()
        user32.GetWindowRect(fg, ctypes.byref(rect))
        info = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
        user32.GetMonitorInfoW(user32.MonitorFromWindow(fg, 2), ctypes.byref(info))
        m = info.rcMonitor
        return rect.left <= m.left and rect.top <= m.top and rect.right >= m.right and rect.bottom >= m.bottom

    # ---------- Mouse ----------
    def on_press(self, e):
        self.drag = (e.x_root, e.y_root, self.root.winfo_x(), self.root.winfo_y(), False)

    def on_drag(self, e):
        if not self.drag:
            return
        sx, sy, wx, wy, moved = self.drag
        dx, dy = e.x_root - sx, e.y_root - sy
        if moved or abs(dx) > 3 or abs(dy) > 3:
            self.drag = (sx, sy, wx, wy, True)
            self.root.geometry(f'+{wx + dx}+{wy + dy}')

    def on_release(self, e):
        moved = self.drag and self.drag[4]
        self.drag = None
        if moved:
            self.save_position()
        else:
            # Delay so a double click opens the dashboard instead of cycling twice
            if self.click_job:
                self.root.after_cancel(self.click_job)
            self.click_job = self.root.after(250, self.cycle_period)

    def on_double(self, e):
        if self.click_job:
            self.root.after_cancel(self.click_job)
            self.click_job = None
        self.open_dashboard()

    def on_menu(self, e):
        self.period_var.set(self.settings['period'])
        self.menu.tk_popup(e.x_root, e.y_root)
        self.menu.grab_release()

    # ---------- Actions ----------
    def cycle_period(self):
        self.click_job = None
        keys = [k for k, _ in PERIODS]
        self.settings['period'] = keys[(keys.index(self.settings['period']) + 1) % len(keys)]
        self.save_settings()
        self.render()

    def on_period_menu(self):
        self.settings['period'] = self.period_var.get()
        self.save_settings()
        self.render()

    def on_currency(self):
        self.settings['currency'] = self.currency_var.get()
        self.save_settings()
        self.render()

    def on_hide_fs(self):
        self.settings['hide_fullscreen'] = self.hide_fs_var.get()
        self.save_settings()

    def on_autostart(self):
        try:
            if self.autostart_var.get():
                pythonw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
                with open(STARTUP_VBS, 'w', encoding='utf-16') as f:
                    f.write(f'CreateObject("WScript.Shell").Run """{pythonw}"" ""{os.path.abspath(__file__)}""", 0, False\r\n')
            elif os.path.exists(STARTUP_VBS):
                os.remove(STARTUP_VBS)
        except OSError:
            self.autostart_var.set(os.path.exists(STARTUP_VBS))

    def open_dashboard(self):
        subprocess.Popen(['cmd', '/c', os.path.join(BASE_DIR, 'start_app_window.bat')],
                         cwd=BASE_DIR, creationflags=CREATE_NO_WINDOW)

    # ---------- Data ----------
    def refresh(self):
        if not self.fetching:
            self.fetching = True
            threading.Thread(target=self.fetch_worker, daemon=True).start()

    def fetch_worker(self):
        try:
            # The first parse after a cold start can take a while
            self.results.put(('ok', fetch_json('/api/summary', timeout=120)))
        except Exception:
            self.results.put(('error', None))

    def poll_results(self):
        try:
            kind, payload = self.results.get_nowait()
        except queue.Empty:
            self.root.after(200, self.poll_results)
            return
        self.fetching = False
        if kind == 'ok':
            self.data, self.status = payload, 'ok'
            self.root.after(REFRESH_MS, self.refresh)
        else:
            if not self.server_started:
                self.start_server()
            self.status = 'loading' if self.server_started and not self.data else 'error'
            self.root.after(1500 if not self.data else REFRESH_MS, self.refresh)
        self.render()
        self.root.after(200, self.poll_results)

    def start_server(self):
        self.server_started = True
        # python.exe (not pythonw): http.server logs to stderr, which is None under pythonw
        python = os.path.join(os.path.dirname(sys.executable), 'python.exe')
        subprocess.Popen([python, os.path.join(BASE_DIR, 'server.py'), '--no-browser'], cwd=BASE_DIR,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)

    # ---------- Settings ----------
    def load_settings(self):
        settings = {'period': 'today', 'currency': 'CNY', 'hide_fullscreen': True, 'right': None, 'y': None}
        try:
            with open(SETTINGS_PATH, encoding='utf-8') as f:
                settings.update(json.load(f))
        except (OSError, ValueError):
            pass
        if settings['period'] not in dict(PERIODS):
            settings['period'] = 'today'
        return settings

    def save_settings(self):
        try:
            os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
            with open(SETTINGS_PATH, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f)
        except OSError:
            pass

    def run(self):
        self.root.mainloop()


def main():
    # One bar at a time
    kernel32.CreateMutexW(None, False, 'TokenTrackerDesktopBar')
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # crisp text on scaled displays
    except (AttributeError, OSError):
        pass
    TokenBar().run()


if __name__ == '__main__':
    main()
