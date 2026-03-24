"""
🤖 AI INFRA AUTOPILOT PRO - V4.0 (DASHBOARD EDITION)
Layout: 3-Column Equal Split (Controls | Events | Activity)
Optimized for: Windows, macOS, Linux, Mobile
"""

import flet as ft
import platform
import subprocess
import json
import threading
import csv
import os
from datetime import datetime
from typing import List, Dict, Any

# ========== CROSS-PLATFORM CONFIGURATION ==========
OS_TYPE = platform.system().lower()
IS_MOBILE = os.getenv("FLET_PLATFORM") in ["android", "ios"]

class SystemScanner:
    @staticmethod
    def scan_logs(log_type: str, count: int) -> List[Dict[str, Any]]:
        if OS_TYPE == "windows": return SystemScanner._scan_windows(log_type, count)
        elif OS_TYPE == "darwin": return SystemScanner._scan_macos(count)
        elif OS_TYPE == "linux": return SystemScanner._scan_linux(count)
        return SystemScanner._scan_mobile_sim(count)

    @staticmethod
    def _scan_windows(log_type: str, count: int) -> List[Dict[str, Any]]:
        try:
            cmd = ["powershell", "-Command", f"Get-WinEvent -FilterHashtable @{{LogName='{log_type}'; StartTime=(Get-Date).AddHours(-24)}} -MaxEvents {count} | Select-Object TimeCreated, LevelDisplayName, ProviderName, Message, Id | ConvertTo-Json"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30, encoding='utf-8', errors='ignore')
            if result.returncode == 0 and result.stdout:
                logs = json.loads(result.stdout)
                return [logs] if isinstance(logs, dict) else logs
            return []
        except: return []

    @staticmethod
    def _scan_macos(count: int) -> List[Dict[str, Any]]:
        try:
            cmd = ["log", "show", "--last", "24h", "--style", "json", "--limit", str(count)]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode == 0 and result.stdout:
                return [{'TimeCreated': e.get('timestamp'), 'LevelDisplayName': 'Error' if e.get('messageType', 0) > 15 else 'Info', 'ProviderName': e.get('processImagePath', 'System'), 'Message': e.get('eventMessage', ''), 'Id': 'macOS'} for e in json.loads(result.stdout)]
            return []
        except: return []

    @staticmethod
    def _scan_linux(count: int) -> List[Dict[str, Any]]:
        try:
            cmd = ["journalctl", "-n", str(count), "--output=json", "--no-pager"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode == 0 and result.stdout:
                return [{'TimeCreated': datetime.fromtimestamp(int(json.loads(l).get('__REALTIME_TIMESTAMP', 0))/1000000).isoformat(), 'LevelDisplayName': 'Error' if int(json.loads(l).get('PRIORITY', 6)) <= 3 else 'Info', 'ProviderName': json.loads(l).get('SYSLOG_IDENTIFIER', 'kernel'), 'Message': json.loads(l).get('MESSAGE', ''), 'Id': json.loads(l).get('_PID', 'N/A')} for l in result.stdout.strip().split('\n') if l]
            return []
        except: return []

    @staticmethod
    def _scan_mobile_sim(count: int) -> List[Dict[str, Any]]:
        return [{'TimeCreated': datetime.now().isoformat(), 'LevelDisplayName': 'Info', 'ProviderName': 'MobileSystem', 'Message': f"Device {platform.machine()} status: Healthy.", 'Id': 'MOB-01'}]

class AppState:
    def __init__(self):
        self.scan_count = 0
        self.is_scanning = False
        self.current_logs: List[Dict] = []

def main(page: ft.Page):
    page.title = "AI Infra PRO | Dashboard"
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.padding = 20
    # Make window wider for 3-column view
    page.window_width = 1300 
    page.window_height = 800
    page.expand = True 

    state, scanner = AppState(), SystemScanner()

    # UI Components
    status_icon = ft.Icon(ft.icons.CIRCLE, color=ft.colors.GREEN, size=12)
    status_text = ft.Text("READY", size=14, weight=ft.FontWeight.BOLD)
    scan_count_text = ft.Text("0", size=32, weight=ft.FontWeight.BOLD)
    results_list = ft.ListView(expand=True, spacing=10)
    activity_log = ft.ListView(expand=True, spacing=4)
    progress_ring = ft.ProgressRing(visible=False, width=24, height=24)

    # Inputs
    scan_depth = ft.Dropdown(label="Max Events", value="50", width=250, options=[ft.dropdown.Option("20"), ft.dropdown.Option("50"), ft.dropdown.Option("100")])
    log_type = ft.Dropdown(label="Log Type", value="System", width=250, visible=(OS_TYPE == "windows"), options=[ft.dropdown.Option("System"), ft.dropdown.Option("Application")])

    # File Picker Logic
    def on_file_result(e: ft.FilePickerResultEvent):
        if e.path:
            try:
                save_path = e.path if e.path.lower().endswith('.csv') else f"{e.path}.csv"
                with open(save_path, 'w', newline='', encoding='utf-8') as f:
                    if state.current_logs:
                        writer = csv.DictWriter(f, fieldnames=state.current_logs[0].keys())
                        writer.writeheader()
                        writer.writerows(state.current_logs)
                        log_act(f"✅ Exported to: {save_path}", ft.colors.BLUE)
            except Exception as ex: log_act(f"❌ Export failed: {str(ex)}", ft.colors.RED)

    file_picker = ft.FilePicker(on_result=on_file_result)
    page.overlay.append(file_picker)

    def log_act(msg, color=ft.colors.GREY_600):
        activity_log.controls.append(ft.Text(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", size=11, color=color))
        activity_log.scroll_to(offset=-1, duration=200)
        page.update()

    def clear_ui(e):
        results_list.controls.clear()
        state.current_logs = []
        log_act("🗑️ UI Cleared", ft.colors.BLUE_GREY)

    def trigger_scan(refresh=False):
        if state.is_scanning: return
        state.is_scanning = True
        progress_ring.visible = True
        status_text.value = "SCANNING..."
        page.update()

        def worker():
            try:
                logs = scanner.scan_logs(log_type.value, int(scan_depth.value))
                state.current_logs = logs
                if not refresh: state.scan_count += 1
                scan_count_text.value = str(state.scan_count)
                results_list.controls.clear()
                for log in logs:
                    is_err = 'err' in str(log.get('LevelDisplayName', '')).lower()
                    results_list.controls.append(ft.Card(ft.Container(
                        content=ft.Column([
                            ft.Text(log.get('ProviderName', 'Unknown'), weight="bold", size=11),
                            ft.Text(log.get('Message', '')[:250], size=10),
                        ]), padding=10, bgcolor=ft.colors.RED_50 if is_err else ft.colors.GREEN_50
                    )))
                log_act(f"✅ {'Refresh' if refresh else 'Scan'} complete", ft.colors.GREEN)
            finally:
                state.is_scanning = False
                progress_ring.visible = False
                status_text.value = "READY"
                page.update()

        threading.Thread(target=worker, daemon=True).start()

    # ========== 3-COLUMN DASHBOARD LAYOUT ==========
    page.add(
        ft.Row([
            # COLUMN 1: CONTROLS
            ft.Container(
                content=ft.Column([
                    ft.Text("🤖 AI INFRA PRO", size=24, weight="bold"),
                    ft.Row([status_icon, status_text], alignment=ft.MainAxisAlignment.START),
                    ft.Divider(),
                    ft.Text("METRICS", size=12, weight="bold", color=ft.colors.GREY_500),
                    ft.Card(
                        ft.Container(
                            ft.Column([
                                ft.Text("TOTAL SCANS", size=10, weight="bold"),
                                scan_count_text
                            ], horizontal_alignment="center"), 
                            padding=20, width=250
                        )
                    ),
                    ft.Divider(),
                    ft.Text("CONFIGURATION", size=12, weight="bold", color=ft.colors.GREY_500),
                    scan_depth,
                    log_type,
                    ft.Divider(),
                    ft.Text("ACTIONS", size=12, weight="bold", color=ft.colors.GREY_500),
                    ft.ElevatedButton("RUN SCAN", icon=ft.icons.PLAY_ARROW, on_click=lambda _: trigger_scan(), width=250, height=45, bgcolor=ft.colors.BLUE_700, color=ft.colors.WHITE),
                    ft.ElevatedButton("REFRESH", icon=ft.icons.REFRESH, on_click=lambda _: trigger_scan(True), width=250),
                    ft.ElevatedButton("CLEAR DATA", icon=ft.icons.DELETE_OUTLINE, on_click=clear_ui, width=250),
                    ft.ElevatedButton("EXPORT CSV", icon=ft.icons.SAVE, on_click=lambda _: file_picker.save_file(file_name="report.csv"), width=250),
                    ft.Row([progress_ring], alignment=ft.MainAxisAlignment.CENTER),
                ], spacing=15, scroll=ft.ScrollMode.AUTO),
                expand=1,
                padding=10,
                border=ft.border.only(right=ft.border.BorderSide(1, ft.colors.GREY_200))
            ),

            # COLUMN 2: SYSTEM EVENTS
            ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.icons.LIST_ALT),
                        ft.Text("SYSTEM EVENTS", size=16, weight="bold"),
                    ]),
                    ft.Text("Real-time results from OS logs", size=11, color=ft.colors.GREY_500),
                    ft.Divider(),
                    results_list
                ]),
                expand=1,
                padding=10,
                border=ft.border.only(right=ft.border.BorderSide(1, ft.colors.GREY_200))
            ),

            # COLUMN 3: ACTIVITY LOG
            ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.icons.HISTORY),
                        ft.Text("ACTIVITY LOG", size=16, weight="bold"),
                    ]),
                    ft.Text("Session history and audit trail", size=11, color=ft.colors.GREY_500),
                    ft.Divider(),
                    activity_log
                ]),
                expand=1,
                padding=10
            ),
        ], expand=True, spacing=0)
    )

if __name__ == "__main__":
    ft.app(target=main)
