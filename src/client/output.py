"""Module output: formats measurements as readable text for the terminal."""


def format_duration(seconds):
    """Formats seconds as text, e.g. "2 days, 3 hours, 5 minutes"."""
    if seconds < 0:
        raise ValueError("The duration must not be negative.")

    days, rest = divmod(int(seconds), 24 * 60 * 60)
    hours, rest = divmod(rest, 60 * 60)
    minutes = rest // 60

    parts = []
    if days:
        parts.append(f"{days} day{'s' if days != 1 else ''}")
    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
    parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
    return ", ".join(parts)


def process_lines(processes, key):
    """Builds one indented line per process with PID, name and value."""
    return [
        f"    {process['name']} (PID {process['pid']}): {process[key]} %"
        for process in processes
    ]


def format_readable(measurements):
    """Turns the measurements from measurement.measure_all() into readable text."""
    system = measurements["system"]
    cpu = measurements["cpu"]
    ram = measurements["ram"]
    network = measurements["network"]
    processes = measurements["processes"]
    temperature = measurements["temperature"]
    battery = measurements["battery"]

    lines = [
        f"Timestamp:   {measurements['timestamp']}",
        f"Hostname:    {system['hostname']}",
        (f"System:      {system['operating_system']} "
         f"{system['os_version']} ({system['architecture']})"),
        (f"CPU:         {cpu['usage_percent']} %, "
         f"{cpu['physical_cores']} cores / {cpu['logical_cores']} threads"),
        (f"RAM:         {ram['usage_percent']} % "
         f"({ram['used_gib']} of {ram['total_gib']} GiB)"),
        f"Swap:        {ram['swap_usage_percent']} %",
        f"Uptime:      {format_duration(measurements['uptime']['uptime_seconds'])}",
    ]

    if temperature["cpu_celsius"] is not None:
        lines.append(f"Temperature: {temperature['cpu_celsius']} °C (CPU)")
    else:
        lines.append(f"Temperature: unknown ({temperature['hint']})")

    if battery is not None:
        power = "plugged in" if battery["power_plugged"] else "on battery"
        lines.append(f"Battery:     {battery['charge_percent']} % ({power})")

    lines.append("Disks:")
    for disk in measurements["disks"]:
        lines.append(
            f"    {disk['path']}: {disk['usage_percent']} % used, "
            f"{disk['free_gib']} GiB free")

    lines.append(
        f"Network:     {network['sent_mib']} MiB sent, "
        f"{network['received_mib']} MiB received")

    lines.append(f"Processes:   {processes['count']} running")
    lines.append("  Highest CPU usage:")
    lines.extend(process_lines(processes["by_cpu"], "cpu_percent"))
    lines.append("  Highest RAM usage:")
    lines.extend(process_lines(processes["by_ram"], "ram_percent"))

    lines.append("Logged-in users:")
    for user in measurements["users"]:
        lines.append(f"    {user['name']} since {user['logged_in_since']}")
    if not measurements["users"]:
        lines.append("    none")

    return "\n".join(lines)
