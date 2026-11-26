
def analyze_workload(processes):
    """Extract simple workload characteristics."""

    bursts = [p["burst"] for p in processes]
    arrivals = [p["arrival"] for p in processes]
    priorities = [p.get("priority", 1) for p in processes]

    average_burst = sum(bursts) / len(bursts)

    burst_variation = (
        max(bursts) - min(bursts)
    )

    simultaneous_arrivals = len(set(arrivals)) == 1

    return {
        "process_count": len(processes),
        "average_burst": round(average_burst, 2),
        "burst_variation": burst_variation,
        "all_arrive_together": simultaneous_arrivals,
        "priority_range": max(priorities) - min(priorities),
    }


def recommend_algorithm(processes, objective):
    """Recommend an algorithm using transparent rules."""

    analysis = analyze_workload(processes)

    if objective == "Minimize average waiting time":
        if analysis["all_arrive_together"]:
            recommendation = "SJF"
            reason = (
                "All processes arrive together, so non-preemptive "
                "SJF is a strong candidate for reducing average "
                "waiting time."
            )
        else:
            recommendation = "SRTF"
            reason = (
                "SRTF can prioritize processes with shorter remaining "
                "execution times as new processes arrive."
            )

    elif objective == "Improve responsiveness":
        recommendation = "Round Robin"
        reason = (
            "Round Robin provides CPU time slices to ready processes. "
            "Its responsiveness depends on the time quantum."
        )

    elif objective == "Respect process priorities":
        recommendation = "Priority"
        reason = (
            "Priority Scheduling selects the available process with "
            "the highest configured priority."
        )

    else:
        recommendation = "FCFS"
        reason = (
            "FCFS offers a simple arrival-order baseline for "
            "comparing the workload."
        )

    return recommendation, reason, analysis

def rank_algorithms(results_by_algorithm, weights):
    """
    Rank scheduling algorithms using weighted performance metrics.
    Lower scores indicate better performance.

    results_by_algorithm format:
    {
        "FCFS": {"gantt": [...], "results": [...]},
        ...
    }

    weights must contain:
    waiting, turnaround, response, context_switches
    """

    metrics = {}

    for name, output in results_by_algorithm.items():
        gantt = sorted(output["gantt"], key=lambda g: g["start"])
        results = output["results"]

        if not results:
            continue

        # Count changes between consecutive executed processes.
        context_switches = sum(
            1
            for previous, current in zip(gantt, gantt[1:])
            if previous["pid"] != current["pid"]
        )

        metrics[name] = {
            "Average Waiting Time": sum(
                r["waiting"] for r in results
            ) / len(results),
            "Average Turnaround Time": sum(
                r["turnaround"] for r in results
            ) / len(results),
            "Average Response Time": sum(
                r["response"] for r in results
            ) / len(results),
            "Context Switches": context_switches,
        }

    if not metrics:
        return []

    metric_weights = {
        "Average Waiting Time": weights.get("waiting", 0),
        "Average Turnaround Time": weights.get("turnaround", 0),
        "Average Response Time": weights.get("response", 0),
        "Context Switches": weights.get("context_switches", 0),
    }

    if any(weight < 0 for weight in metric_weights.values()):
        raise ValueError("Weights cannot be negative.")

    total_weight = sum(metric_weights.values())
    if total_weight <= 0:
        raise ValueError("At least one weight must be positive.")

    # Normalize weights so they sum to 1.
    metric_weights = {
        metric: weight / total_weight
        for metric, weight in metric_weights.items()
    }

    # Find the minimum and maximum value of each metric.
    ranges = {}
    for metric in metric_weights:
        values = [m[metric] for m in metrics.values()]
        ranges[metric] = (min(values), max(values))

    rankings = []

    for name, values in metrics.items():
        score = 0

        for metric, weight in metric_weights.items():
            minimum, maximum = ranges[metric]

            # Lower values are better.
            if maximum == minimum:
                normalized = 0
            else:
                normalized = (
                    (values[metric] - minimum)
                    / (maximum - minimum)
                )

            score += normalized * weight

        rankings.append({
            "Algorithm": name,
            **values,
            "Score": round(score, 4),
        })

    # Lower score means better overall performance.
    rankings.sort(key=lambda row: row["Score"])

    for rank, row in enumerate(rankings, start=1):
        row["Rank"] = rank

    return rankings
