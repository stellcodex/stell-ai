"""Native Windows host sampling; foreground flags require trusted caller."""
import ctypes
from ctypes import wintypes
import sys
import time
from runtime_app.academy_resources import HostState

class MemoryStatus(ctypes.Structure):
    _fields_ = [("length",wintypes.DWORD),("load",wintypes.DWORD)] + [(name,ctypes.c_ulonglong) for name in ("total_phys","avail_phys","total_page","avail_page","total_virtual","avail_virtual","avail_extended")]

def cpu_percent(before, after):
    idle,kernel,user = (b-a for a,b in zip(before,after))
    total = kernel+user
    if min(idle,kernel,user)<0 or total<=0 or idle>total:
        raise ValueError("Invalid CPU counters")
    return 100*(total-idle)/total

def sample(foreground):
    if sys.platform != "win32":
        raise RuntimeError("Native Windows host required")
    kernel = ctypes.WinDLL("kernel32",use_last_error=True)
    def counters():
        values = [wintypes.FILETIME() for _ in range(3)]
        if not kernel.GetSystemTimes(*(ctypes.byref(v) for v in values)):
            raise ctypes.WinError(ctypes.get_last_error())
        return tuple((v.dwHighDateTime<<32)|v.dwLowDateTime for v in values)
    before=counters()
    time.sleep(0.5)
    after=counters()
    memory=MemoryStatus()
    memory.length=ctypes.sizeof(memory)
    if not kernel.GlobalMemoryStatusEx(ctypes.byref(memory)):
        raise ctypes.WinError(ctypes.get_last_error())
    measured=time.monotonic()
    cad,interactive=foreground()
    if type(cad) is not bool or type(interactive) is not bool:
        raise ValueError("Trusted foreground status required")
    return HostState(int(memory.avail_phys),cpu_percent(before,after),cad,interactive,time.monotonic()-measured)
