import platform
import psutil

# Betriebssystem & CPU
print(f"System: {platform.system()} {platform.release()}")
print(f"Prozessor: {platform.processor()}")
print(f"CPU-Kerne (physisch/logisch): {psutil.cpu_count(logical=False)} / {psutil.cpu_count(logical=True)}")
print(f"CPU-Auslastung: {psutil.cpu_percent(interval=1)} %")

print("-" * 30)

# Arbeitsspeicher (RAM)
ram = psutil.virtual_memory()
print(f"RAM Gesamt: {ram.total / (1024**3):.2f} GB")
print(f"RAM Verfügbar: {ram.available / (1024**3):.2f} GB")
print(f"RAM Auslastung: {ram.percent} %")

print("-" * 30)

# Festplatte (Root-Partition)
disk = psutil.disk_usage('/')
print(f"Festplatte Gesamt: {disk.total / (1024**3):.2f} GB")
print(f"Festplatte Frei: {disk.free / (1024**3):.2f} GB")
print(f"Festplatte Belegt: {disk.percent} %")

# Akku (falls vorhanden)
battery = psutil.sensors_battery()
if battery:
    print("-" * 30)
    print(f"Akkustand: {battery.percent}% (Netzteil angeschlossen: {battery.power_plugged})")
