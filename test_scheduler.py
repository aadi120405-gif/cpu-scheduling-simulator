from recommender import rank_algorithms
from scheduler import mlfq
from scheduler import (
    fcfs,
    sjf,
    srtf,
    priority_scheduling,
    round_robin,
)


def verify_results(name, processes, gantt, results):
    assert len(results) == len(processes), name

    # Every process must execute for exactly its burst time.
    for p in processes:
        segments = [g for g in gantt if g["pid"] == p["pid"]]

        assert sum(g["end"] - g["start"] for g in segments) == p["burst"]
        assert segments, f"{name}: {p['pid']} never executed"

    # Verify process-level performance metrics.
    for r in results:
        assert r["completion"] >= r["arrival"]
        assert r["turnaround"] == r["completion"] - r["arrival"]
        assert r["waiting"] == r["turnaround"] - r["burst"]
        assert r["response"] >= 0
        assert r["waiting"] >= 0

    # No two processes may execute simultaneously.
    timeline = sorted(gantt, key=lambda g: g["start"])

    for previous, current in zip(timeline, timeline[1:]):
        assert previous["end"] <= current["start"], (
            f"{name}: overlapping execution segments"
        )


def run_tests():
    workloads = [
        [
            {"pid": "P1", "arrival": 0, "burst": 5, "priority": 3},
            {"pid": "P2", "arrival": 1, "burst": 3, "priority": 1},
            {"pid": "P3", "arrival": 2, "burst": 1, "priority": 2},
        ],
        [
            {"pid": "P1", "arrival": 4, "burst": 3, "priority": 2},
            {"pid": "P2", "arrival": 8, "burst": 2, "priority": 1},
        ],
        [
            {"pid": "P1", "arrival": 0, "burst": 7, "priority": 2},
            {"pid": "P2", "arrival": 0, "burst": 2, "priority": 1},
            {"pid": "P3", "arrival": 0, "burst": 4, "priority": 3},
        ],
    ]

    for index, processes in enumerate(workloads, start=1):
        algorithms = {
            "FCFS": lambda: fcfs(processes),
            "SJF": lambda: sjf(processes),
            "SRTF": lambda: srtf(processes),
            "Priority": lambda: priority_scheduling(processes),
            "Round Robin": lambda: round_robin(processes, 2),
        }

        for name, execute in algorithms.items():
            gantt, results = execute()
            verify_results(name, processes, gantt, results)

        print(f"Workload {index}: all five algorithms passed")

    print("All scheduling validation tests passed!")


def run_edge_case_tests():
    # Test 1: CPU remains idle until the first process arrives.
    idle_workload = [
        {"pid": "P1", "arrival": 5, "burst": 3, "priority": 2},
        {"pid": "P2", "arrival": 9, "burst": 2, "priority": 1},
    ]

    algorithms = {
        "FCFS": lambda: fcfs(idle_workload),
        "SJF": lambda: sjf(idle_workload),
        "SRTF": lambda: srtf(idle_workload),
        "Priority": lambda: priority_scheduling(idle_workload),
        "Round Robin": lambda: round_robin(idle_workload, 2),
    }

    for name, execute in algorithms.items():
        gantt, results = execute()
        verify_results(name, idle_workload, gantt, results)

        # P1 must start when it arrives, not before.
        p1 = next(r for r in results if r["pid"] == "P1")
        assert p1["start"] == 5, f"{name}: incorrect P1 start time"

    print("Edge case 1: CPU idle time passed")

    # Test 2: All processes arrive at the same time.
    simultaneous_workload = [
        {"pid": "P1", "arrival": 0, "burst": 4, "priority": 3},
        {"pid": "P2", "arrival": 0, "burst": 2, "priority": 1},
        {"pid": "P3", "arrival": 0, "burst": 3, "priority": 2},
    ]

    algorithms = {
        "FCFS": lambda: fcfs(simultaneous_workload),
        "SJF": lambda: sjf(simultaneous_workload),
        "SRTF": lambda: srtf(simultaneous_workload),
        "Priority": lambda: priority_scheduling(simultaneous_workload),
        "Round Robin": lambda: round_robin(simultaneous_workload, 2),
    }

    for name, execute in algorithms.items():
        gantt, results = execute()
        verify_results(name, simultaneous_workload, gantt, results)

    print("Edge case 2: Simultaneous arrivals passed")

    # Test 3: Round Robin must reject a zero quantum.
    try:
        round_robin(simultaneous_workload, 0)
        assert False, "Round Robin should reject a zero quantum"
    except ValueError:
        pass

    print("Edge case 3: Invalid quantum passed")

def test_weighted_ranking():
    from scheduler import fcfs, sjf, srtf, priority_scheduling, round_robin

    processes = [
        {"pid": "P1", "arrival": 0, "burst": 7, "priority": 2},
        {"pid": "P2", "arrival": 0, "burst": 2, "priority": 1},
        {"pid": "P3", "arrival": 0, "burst": 4, "priority": 3},
    ]

    algorithms = {
        "FCFS": lambda: fcfs(processes),
        "SJF": lambda: sjf(processes),
        "SRTF": lambda: srtf(processes),
        "Priority": lambda: priority_scheduling(processes),
        "Round Robin": lambda: round_robin(processes, 2),
    }

    results_by_algorithm = {}

    for name, execute in algorithms.items():
        gantt, results = execute()
        results_by_algorithm[name] = {
            "gantt": gantt,
            "results": results,
        }

    weights = {
        "waiting": 0.4,
        "turnaround": 0.3,
        "response": 0.2,
        "context_switches": 0.1,
    }

    rankings = rank_algorithms(results_by_algorithm, weights)

    assert len(rankings) == 5
    assert rankings[0]["Rank"] == 1
    assert rankings[-1]["Rank"] == 5
    assert all("Score" in row for row in rankings)
    assert all(
        rankings[i]["Score"] <= rankings[i + 1]["Score"]
        for i in range(len(rankings) - 1)
    )

    print("\nWeighted algorithm ranking test passed!")
    for row in rankings:
        print(
            f'{row["Rank"]}. {row["Algorithm"]}: '
            f'Score = {row["Score"]}'
        )


def test_mlfq():
    processes = [
        {"pid": "P1", "arrival": 0, "burst": 8, "priority": 2},
        {"pid": "P2", "arrival": 1, "burst": 3, "priority": 1},
        {"pid": "P3", "arrival": 2, "burst": 5, "priority": 3},
    ]

    gantt, results = mlfq(processes, quantum1=2, quantum2=4)

    verify_results("MLFQ", processes, gantt, results)

    # Check completion and total CPU execution for every process.
    for p in processes:
        segments = [g for g in gantt if g["pid"] == p["pid"]]
        executed = sum(g["end"] - g["start"] for g in segments)

        assert executed == p["burst"], (
            f'{p["pid"]}: expected {p["burst"]}, got {executed}'
        )

    # Verify no execution segments overlap.
    timeline = sorted(gantt, key=lambda g: g["start"])

    for previous, current in zip(timeline, timeline[1:]):
        assert previous["end"] <= current["start"]

    # Invalid quantum must be rejected.
    try:
        mlfq(processes, quantum1=0, quantum2=4)
        assert False, "MLFQ should reject a zero quantum"
    except ValueError:
        pass

    print("MLFQ validation tests passed!")



if __name__ == "__main__":
    run_tests()
    run_edge_case_tests()
    test_weighted_ranking()
    test_mlfq()
