
def build_results(processes, gantt):
    """Calculate process metrics from a Gantt timeline."""
    results = []

    for p in processes:
        pid = p["pid"]
        segments = [g for g in gantt if g["pid"] == pid]

        if not segments:
            raise ValueError(f"Process {pid} never executed.")

        first_start = min(g["start"] for g in segments)
        completion = max(g["end"] for g in segments)
        turnaround = completion - p["arrival"]
        waiting = turnaround - p["burst"]

        results.append({
            "pid": pid,
            "arrival": p["arrival"],
            "burst": p["burst"],
            "start": first_start,
            "completion": completion,
            "turnaround": turnaround,
            "waiting": waiting,
            "response": first_start - p["arrival"],
        })

    return results


def add_segment(gantt, pid, start, end):
    """Merge consecutive execution of the same process."""
    if start == end:
        return

    if (
        gantt
        and gantt[-1]["pid"] == pid
        and gantt[-1]["end"] == start
    ):
        gantt[-1]["end"] = end
    else:
        gantt.append({
            "pid": pid,
            "start": start,
            "end": end,
        })


def fcfs(processes):
    """First Come, First Served scheduling."""
    ordered = sorted(
        processes,
        key=lambda p: (p["arrival"], p["pid"]),
    )

    time = 0
    gantt = []

    for p in ordered:
        start = max(time, p["arrival"])
        end = start + p["burst"]

        add_segment(gantt, p["pid"], start, end)
        time = end

    return gantt, build_results(processes, gantt)


def sjf(processes):
    """Non-preemptive Shortest Job First."""
    remaining = processes.copy()
    time = 0
    gantt = []

    while remaining:
        available = [
            p for p in remaining
            if p["arrival"] <= time
        ]

        if not available:
            time = min(p["arrival"] for p in remaining)
            continue

        p = min(
            available,
            key=lambda p: (
                p["burst"],
                p["arrival"],
                p["pid"],
            ),
        )

        end = time + p["burst"]
        add_segment(gantt, p["pid"], time, end)

        time = end
        remaining.remove(p)

    return gantt, build_results(processes, gantt)


def srtf(processes):
    """Preemptive Shortest Remaining Time First."""
    remaining = {p["pid"]: p["burst"] for p in processes}
    first_start = {}
    completion = {}
    gantt = []
    time = 0

    while len(completion) < len(processes):
        available = [
            p for p in processes
            if p["arrival"] <= time
            and remaining[p["pid"]] > 0
        ]

        if not available:
            time = min(
                p["arrival"] for p in processes
                if remaining[p["pid"]] > 0
            )
            continue

        p = min(
            available,
            key=lambda p: (
                remaining[p["pid"]],
                p["arrival"],
                p["pid"],
            ),
        )

        pid = p["pid"]
        first_start.setdefault(pid, time)

        add_segment(gantt, pid, time, time + 1)
        remaining[pid] -= 1
        time += 1

        if remaining[pid] == 0:
            completion[pid] = time

    results = []

    for p in processes:
        pid = p["pid"]
        turnaround = completion[pid] - p["arrival"]

        results.append({
            "pid": pid,
            "arrival": p["arrival"],
            "burst": p["burst"],
            "start": first_start[pid],
            "completion": completion[pid],
            "turnaround": turnaround,
            "waiting": turnaround - p["burst"],
            "response": first_start[pid] - p["arrival"],
        })

    return gantt, results


def priority_scheduling(processes):
    """Non-preemptive Priority; smaller number means higher priority."""
    remaining = processes.copy()
    time = 0
    gantt = []

    while remaining:
        available = [
            p for p in remaining
            if p["arrival"] <= time
        ]

        if not available:
            time = min(p["arrival"] for p in remaining)
            continue

        p = min(
            available,
            key=lambda p: (
                p["priority"],
                p["arrival"],
                p["pid"],
            ),
        )

        end = time + p["burst"]
        add_segment(gantt, p["pid"], time, end)

        time = end
        remaining.remove(p)

    return gantt, build_results(processes, gantt)


def round_robin(processes, quantum):
    """Round Robin scheduling."""
    if quantum <= 0:
        raise ValueError("Time quantum must be greater than zero.")

    ordered = sorted(
        processes,
        key=lambda p: (p["arrival"], p["pid"]),
    )

    remaining = {p["pid"]: p["burst"] for p in processes}
    time = 0
    index = 0
    queue = []
    gantt = []

    while index < len(ordered) or queue:
        if not queue and index < len(ordered):
            time = max(time, ordered[index]["arrival"])

            while (
                index < len(ordered)
                and ordered[index]["arrival"] <= time
            ):
                queue.append(ordered[index])
                index += 1

        if not queue:
            continue

        p = queue.pop(0)
        pid = p["pid"]

        run_time = min(quantum, remaining[pid])
        end = time + run_time

        add_segment(gantt, pid, time, end)

        time = end
        remaining[pid] -= run_time

        while (
            index < len(ordered)
            and ordered[index]["arrival"] <= time
        ):
            queue.append(ordered[index])
            index += 1

        if remaining[pid] > 0:
            queue.append(p)

    return gantt, build_results(processes, gantt)


def mlfq(processes, quantum1=2, quantum2=4):
    """
    Three-level Multilevel Feedback Queue scheduling.

    Queue 1: Round Robin with quantum1.
    Queue 2: Round Robin with quantum2.
    Queue 3: FCFS.

    Processes that exhaust their quantum are demoted.
    A higher-priority arrival can preempt a lower queue.
    An interrupted process retains its current queue level.
    """

    if quantum1 <= 0 or quantum2 <= 0:
        raise ValueError("MLFQ time quanta must be positive.")

    if not processes:
        return [], []

    process_list = [p.copy() for p in processes]

    pids = [p["pid"] for p in process_list]
    if len(set(pids)) != len(pids):
        raise ValueError("Process IDs must be unique.")

    for p in process_list:
        if p["arrival"] < 0:
            raise ValueError("Arrival times cannot be negative.")
        if p["burst"] <= 0:
            raise ValueError("Burst times must be positive.")

    remaining = {p["pid"]: p["burst"] for p in process_list}
    queues = [[], [], []]
    arrived = set()
    first_start = {}
    completion = {}
    gantt = []
    time = 0

    ordered = sorted(
        process_list,
        key=lambda p: (p["arrival"], p["pid"]),
    )

    next_arrival_index = 0

    def add_arrivals():
        """Add newly arrived processes to Queue 1."""
        nonlocal next_arrival_index

        while (
            next_arrival_index < len(ordered)
            and ordered[next_arrival_index]["arrival"] <= time
        ):
            p = ordered[next_arrival_index]
            queues[0].append(p["pid"])
            arrived.add(p["pid"])
            next_arrival_index += 1

    while len(completion) < len(process_list):
        add_arrivals()

        # Advance time if every queue is empty.
        if not any(queues):
            if next_arrival_index < len(ordered):
                time = max(
                    time,
                    ordered[next_arrival_index]["arrival"],
                )
                add_arrivals()
                continue

        # Select the highest-priority nonempty queue.
        level = next(
            i for i, queue in enumerate(queues) if queue
        )
        pid = queues[level].pop(0)

        if level == 0:
            quantum = quantum1
        elif level == 1:
            quantum = quantum2
        else:
            quantum = remaining[pid]

        executed = 0

        while executed < quantum:
            first_start.setdefault(pid, time)

            add_segment(gantt, pid, time, time + 1)

            time += 1
            executed += 1
            remaining[pid] -= 1

            if remaining[pid] == 0:
                completion[pid] = time
                break

            add_arrivals()

            # A new Queue 1 process preempts Queue 2 or Queue 3.
            if level > 0 and queues[0]:
                break

        if remaining[pid] > 0:
            if level == 0:
                if executed >= quantum1:
                    queues[1].append(pid)
                else:
                    queues[0].append(pid)

            elif level == 1:
                if executed >= quantum2:
                    queues[2].append(pid)
                else:
                    queues[1].append(pid)

            else:
                # Queue 3 uses FCFS. If preempted, resume at the front.
                queues[2].insert(0, pid)

    results = []

    for p in process_list:
        pid = p["pid"]
        turnaround = completion[pid] - p["arrival"]

        results.append({
            "pid": pid,
            "arrival": p["arrival"],
            "burst": p["burst"],
            "start": first_start[pid],
            "completion": completion[pid],
            "turnaround": turnaround,
            "waiting": turnaround - p["burst"],
            "response": first_start[pid] - p["arrival"],
        })

    return gantt, results
