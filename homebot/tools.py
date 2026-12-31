from __future__ import annotations
"""Read-only tools; no shell execution and no network access."""
from pathlib import Path
import shutil
import time

PROC = Path("/proc")
THERMAL = Path("/sys/class/thermal/thermal_zone0/temp")


def cpu_temperature() -> float | None:
    try:
        return round(int(THERMAL.read_text().strip()) / 1000, 1)
    except (OSError, ValueError):
        return None


def _cpu_times() -> tuple[int, int]:
    fields = (PROC / "stat").read_text().splitlines()[0].split()
    counters = list(map(int, fields[1:9]))
    return sum(counters), counters[3] + counters[4]


def cpu_usage() -> float:
    total_a, idle_a = _cpu_times()
    time.sleep(0.25)
    total_b, idle_b = _cpu_times()
    delta = total_b - total_a
    if delta <= 0:
        return 0.0
    return round(max(0.0, min(100.0, 100 * (1 - (idle_b-idle_a)/delta))), 1)


def memory_usage() -> tuple[int, int]:
    memory = {}
    for line in (PROC / "meminfo").read_text().splitlines():
        key, _, value = line.partition(":")
        if key in {"MemTotal", "MemAvailable", "MemFree", "Buffers", "Cached"}:
            memory[key] = int(value.split()[0])
    total = memory["MemTotal"]
    available = memory.get("MemAvailable", sum(memory.get(k, 0) for k in ("MemFree", "Buffers", "Cached")))
    return round((total - available)/1024), round(total/1024)


def get_temperature() -> str:
    temperature = cpu_temperature()
    return "CPU 온도를 읽을 수 없습니다." if temperature is None else f"🌡️ CPU 온도: {temperature:.1f}°C"


def get_server_status() -> str:
    cpu = cpu_usage()
    used, total = memory_usage()
    disk = shutil.disk_usage("/")
    uptime = int(float((PROC / "uptime").read_text().split()[0]))
    days, remainder = divmod(uptime, 86400)
    hours, remainder = divmod(remainder, 3600)
    return "\n".join([
        "🟢 홈서버 상태",
        f"CPU 사용량: {cpu:.1f}%",
        f"RAM: {used} / {total} MiB ({used / total * 100:.1f}%)",
        f"루트 디스크 (/): {disk.used / 2**30:.1f} / {disk.total / 2**30:.1f} GiB ({disk.used / disk.total * 100:.1f}%)",
        get_temperature(),
        f"가동 시간: {days}일 {hours}시간 {remainder // 60}분",
    ])


TOOLS = {
    "status": get_server_status,
    "temperature": get_temperature,
}
