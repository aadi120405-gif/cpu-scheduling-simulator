
from evaluation import evaluate_workloads


def test_batch_evaluation():
    workloads = [
        [
            {"pid": "P1", "arrival": 0, "burst": 5, "priority": 2},
            {"pid": "P2", "arrival": 1, "burst": 3, "priority": 1},
            {"pid": "P3", "arrival": 2, "burst": 4, "priority": 3},
        ],
        [
            {"pid": "P1", "arrival": 3, "burst": 4, "priority": 1},
            {"pid": "P2", "arrival": 5, "burst": 2, "priority": 3},
            {"pid": "P3", "arrival": 6, "burst": 5, "priority": 2},
        ],
    ]

    weights = {
        "waiting": 0.4,
        "turnaround": 0.3,
        "response": 0.2,
        "context_switches": 0.1,
    }

    results, agreement_rate = evaluate_workloads(
        workloads=workloads,
        weights=weights,
        objective="Minimize average waiting time",
        quantum=2,
    )

    expected_algorithms = {
        "FCFS", "SJF", "SRTF",
        "Priority", "Round Robin", "MLFQ",
    }

    assert len(results) == 12, (
        f"Expected 12 rows, got {len(results)}"
    )

    assert set(results["Algorithm"]) == expected_algorithms

    assert results.groupby("Workload").size().eq(6).all()

    assert 0 <= agreement_rate <= 100

    print("Batch evaluation tests passed!")
    print("Workloads tested:", results["Workload"].nunique())
    print("Algorithm runs:", len(results))
    print("Recommendation agreement:", f"{agreement_rate:.1f}%")


if __name__ == "__main__":
    test_batch_evaluation()
