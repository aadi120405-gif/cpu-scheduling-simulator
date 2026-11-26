
import pandas as pd

from scheduler import (
    fcfs,
    sjf,
    srtf,
    priority_scheduling,
    round_robin,
    mlfq,
)

from recommender import rank_algorithms, recommend_algorithm


def evaluate_workloads(workloads, weights, objective, quantum=2):
    """
    Evaluate six scheduling algorithms across multiple workloads.

    Returns:
        results_df: Detailed metrics for each algorithm and workload.
        agreement_rate: Percentage of evaluated workloads where the
                        recommended algorithm matches the best weighted
                        algorithm by name.
    """

    algorithms = {
        "FCFS": lambda processes: fcfs(processes),
        "SJF": lambda processes: sjf(processes),
        "SRTF": lambda processes: srtf(processes),
        "Priority": lambda processes: priority_scheduling(processes),
        "Round Robin": lambda processes: round_robin(
            processes, quantum
        ),
        "MLFQ": lambda processes: mlfq(
            processes,
            quantum1=2,
            quantum2=4,
        ),
    }

    evaluation_rows = []
    agreement_count = 0
    evaluated_workloads = 0

    name_mapping = {
        "SJF (Non-preemptive)": "SJF",
        "SRTF (Preemptive)": "SRTF",
        "Priority (Non-preemptive)": "Priority",
    }

    for workload_number, processes in enumerate(workloads, start=1):
        results_by_algorithm = {}

        # Run all six algorithms on the same workload.
        for name, algorithm in algorithms.items():
            gantt, results = algorithm(processes)

            results_by_algorithm[name] = {
                "gantt": gantt,
                "results": results,
            }

        # Calculate weighted rankings for this workload.
        rankings = rank_algorithms(
            results_by_algorithm,
            weights,
        )

        if not rankings:
            continue

        evaluated_workloads += 1

        # Identify the best weighted algorithm.
        best_algorithm = rankings[0]["Algorithm"]

        # Get the rule-based recommendation.
        recommended, reason, analysis = recommend_algorithm(
            processes,
            objective,
        )

        # Normalize the recommendation name.
        recommended_name = name_mapping.get(
            recommended,
            recommended,
        )

        # A match occurs only when both methods select the same algorithm.
        matched = (
            recommended_name == best_algorithm
        )

        if matched:
            agreement_count += 1

        # Record metrics for every algorithm in this workload.
        for row in rankings:
            evaluation_rows.append({
                "Workload": workload_number,
                "Algorithm": row["Algorithm"],
                "Average Waiting Time": round(
                    row["Average Waiting Time"], 3
                ),
                "Average Turnaround Time": round(
                    row["Average Turnaround Time"], 3
                ),
                "Average Response Time": round(
                    row["Average Response Time"], 3
                ),
                "Context Switches": row["Context Switches"],
                "Weighted Score": row["Score"],
                "Weighted Rank": row["Rank"],
                "Recommended Algorithm": recommended_name,
                "Best Weighted Algorithm": best_algorithm,
                "Recommendation Matches": matched,
            })

    # Convert all evaluation results into a DataFrame.
    results_df = pd.DataFrame(evaluation_rows)

    # Calculate agreement across evaluated workloads.
    agreement_rate = (
        agreement_count / evaluated_workloads * 100
        if evaluated_workloads > 0
        else 0.0
    )

    return results_df, agreement_rate
