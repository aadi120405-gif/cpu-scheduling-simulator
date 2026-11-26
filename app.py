
import streamlit as st
import pandas as pd
import plotly.express as px
from recommender import recommend_algorithm
from recommender import rank_algorithms
from evaluation import evaluate_workloads

from scheduler import (
    fcfs,
    sjf,
    srtf,
    priority_scheduling,
    round_robin,
    mlfq
)

st.set_page_config(
    page_title="CPU Scheduling Simulator",
    page_icon="⚙️",
    layout="wide"
)

st.title("Interactive CPU Scheduling Simulator")
st.caption("Simulate, visualize, and compare CPU scheduling algorithms.")

algorithm = st.selectbox(
    "Choose a scheduling algorithm",
    [
        "FCFS",
        "SJF (Non-preemptive)",
        "SRTF (Preemptive)",
        "Priority (Non-preemptive)",
        "Round Robin",
        "MLFQ"
    ]
)

st.subheader("Process Input")

number = st.number_input(
    "Number of processes",
    min_value=1,
    max_value=20,
    value=3,
    step=1
)

processes = []

for i in range(int(number)):
    st.markdown(f"**Process P{i + 1}**")
    c1, c2, c3 = st.columns(3)

    with c1:
        arrival = st.number_input(
            f"Arrival Time",
            min_value=0,
            value=i,
            step=1,
            key=f"arrival_{i}"
        )

    with c2:
        burst = st.number_input(
            "Burst Time",
            min_value=1,
            value=[5, 3, 1][i % 3],
            step=1,
            key=f"burst_{i}"
        )

    with c3:
        priority = st.number_input(
            "Priority (1 = highest)",
            min_value=1,
            max_value=10,
            value=2,
            step=1,
            key=f"priority_{i}"
        )

    processes.append({
        "pid": f"P{i + 1}",
        "arrival": int(arrival),
        "burst": int(burst),
        "priority": int(priority)
    })


quantum = 2
mlfq_quantum1 = 2
mlfq_quantum2 = 4

if algorithm == "Round Robin":
    quantum = st.number_input(
        "Time Quantum",
        min_value=1,
        value=2,
        step=1
    )

elif algorithm == "MLFQ":
    st.subheader("MLFQ Configuration")

    mlfq_quantum1 = st.number_input(
        "Queue 1 Time Quantum",
        min_value=1,
        value=2,
        step=1,
        key="mlfq_q1"
    )

    mlfq_quantum2 = st.number_input(
        "Queue 2 Time Quantum",
        min_value=1,
        value=4,
        step=1,
        key="mlfq_q2"
    )

    st.info(
        "Queue 1: Round Robin | "
        "Queue 2: Round Robin | "
        "Queue 3: FCFS"
    )



if st.button("Run Simulation", type="primary"):
    if algorithm == "FCFS":
        gantt, results = fcfs(processes)

    elif algorithm == "SJF (Non-preemptive)":
        gantt, results = sjf(processes)

    elif algorithm == "SRTF (Preemptive)":
        gantt, results = srtf(processes)

    elif algorithm == "Priority (Non-preemptive)":
        gantt, results = priority_scheduling(processes)

    elif algorithm == "Round Robin":
        gantt, results = round_robin(
            processes, int(quantum)
        )

    elif algorithm == "MLFQ":
        gantt, results = mlfq(
            processes,
            quantum1=int(mlfq_quantum1),
            quantum2=int(mlfq_quantum2),
        )

    df = pd.DataFrame(results)
    df = df.sort_values("pid").reset_index(drop=True)


    st.subheader("Gantt Chart")

    
    st.subheader("Gantt Chart")

    gantt_df = pd.DataFrame(gantt)

    fig = px.bar(
        gantt_df,
        x=gantt_df["end"] - gantt_df["start"],
        y="pid",
        base="start",
        orientation="h",
        color="pid",
        hover_data={
            "start": True,
            "end": True,
            "pid": True
        },
        labels={
            "x": "Execution Duration",
            "pid": "Process"
        },
        title=f"{algorithm} Execution Timeline"
    )

    fig.update_layout(
        xaxis_title="Simulation Time",
        yaxis_title="Process",
        xaxis=dict(
            type="linear",
            rangemode="tozero"
        ),
        showlegend=False,
        height=400
    )

    fig.update_yaxes(autorange="reversed")

    st.plotly_chart(fig, use_container_width=True)


    st.subheader("Process Performance Metrics")

    st.dataframe(df, use_container_width=True, hide_index=True)

    st.subheader("Performance Summary")

    c1, c2, c3 = st.columns(3)

    c1.metric("Average Waiting Time", f'{df["waiting"].mean():.2f}')
    c2.metric("Average Turnaround Time", f'{df["turnaround"].mean():.2f}')
    c3.metric("Average Response Time", f'{df["response"].mean():.2f}')

    total_burst = sum(p["burst"] for p in processes)
    first_arrival = min(p["arrival"] for p in processes)
    last_completion = max(p["completion"] for p in results)
    elapsed = last_completion - first_arrival

    cpu_utilization = (
        total_burst / elapsed * 100 if elapsed > 0 else 0
    )
    throughput = len(processes) / elapsed if elapsed > 0 else 0

    context_switches = sum(
        1 for i in range(1, len(gantt))
        if gantt[i]["pid"] != gantt[i - 1]["pid"]
    )

    c4, c5, c6 = st.columns(3)
    c4.metric("CPU Utilization", f"{cpu_utilization:.2f}%")
    c5.metric("Throughput", f"{throughput:.3f} processes/unit")
    c6.metric("Context Switches", context_switches)


st.divider()
st.header("Algorithm Comparison")

if st.button("Compare All Algorithms", type="primary"):

    algorithms = {
        "FCFS": lambda: fcfs(processes),
        "SJF": lambda: sjf(processes),
        "SRTF": lambda: srtf(processes),
        "Priority": lambda: priority_scheduling(processes),
        "Round Robin": lambda: round_robin(processes, int(quantum)),
        "MLFQ": lambda: mlfq(
            processes,
            quantum1=2,
            quantum2=4,
        ),
    }

    comparison = []

    for name, run_algorithm in algorithms.items():
        gantt, results = run_algorithm()

        df = pd.DataFrame(results)

        total_burst = sum(p["burst"] for p in processes)
        first_arrival = min(p["arrival"] for p in processes)
        last_completion = max(r["completion"] for r in results)
        elapsed = last_completion - first_arrival

        cpu_utilization = (
            total_burst / elapsed * 100 if elapsed > 0 else 0
        )

        throughput = (
            len(processes) / elapsed if elapsed > 0 else 0
        )

        context_switches = sum(
            1 for i in range(1, len(gantt))
            if gantt[i]["pid"] != gantt[i - 1]["pid"]
        )

        comparison.append({
            "Algorithm": name,
            "Avg Waiting Time": round(df["waiting"].mean(), 2),
            "Avg Turnaround Time": round(df["turnaround"].mean(), 2),
            "Avg Response Time": round(df["response"].mean(), 2),
            "CPU Utilization (%)": round(cpu_utilization, 2),
            "Throughput": round(throughput, 3),
            "Context Switches": context_switches,
        })

    comparison_df = pd.DataFrame(comparison)

    st.subheader("Performance Comparison Table")
    st.dataframe(comparison_df, use_container_width=True, hide_index=True)

    st.subheader("Average Waiting Time Comparison")

    chart = px.bar(
        comparison_df,
        x="Algorithm",
        y="Avg Waiting Time",
        title="Average Waiting Time by Algorithm",
        text="Avg Waiting Time"
    )

    st.plotly_chart(chart, use_container_width=True)

    st.subheader("Average Turnaround Time Comparison")

    chart2 = px.bar(
        comparison_df,
        x="Algorithm",
        y="Avg Turnaround Time",
        title="Average Turnaround Time by Algorithm",
        text="Avg Turnaround Time"
    )

    st.plotly_chart(chart2, use_container_width=True)

st.divider()
st.header("Weighted Algorithm Ranking")

st.write(
    "Adjust the importance of each metric to rank the scheduling "
    "algorithms for the current workload."
)

waiting_weight = st.slider(
    "Average Waiting Time Importance",
    min_value=0, max_value=100, value=40, key="rank_waiting"
)

turnaround_weight = st.slider(
    "Average Turnaround Time Importance",
    min_value=0, max_value=100, value=30, key="rank_turnaround"
)

response_weight = st.slider(
    "Average Response Time Importance",
    min_value=0, max_value=100, value=20, key="rank_response"
)

switch_weight = st.slider(
    "Context Switches Importance",
    min_value=0, max_value=100, value=10, key="rank_switches"
)

total_weight = (
    waiting_weight + turnaround_weight
    + response_weight + switch_weight
)

if total_weight > 0:
    st.caption(
        "Normalized importance — "
        f"Waiting: {waiting_weight / total_weight * 100:.1f}% | "
        f"Turnaround: {turnaround_weight / total_weight * 100:.1f}% | "
        f"Response: {response_weight / total_weight * 100:.1f}% | "
        f"Context switches: {switch_weight / total_weight * 100:.1f}%"
    )
else:
    st.warning("Set at least one metric importance above zero.")

evaluation_objective = st.selectbox(
    "Objective for recommendation evaluation",
    [
        "Minimize average waiting time",
        "Improve responsiveness",
        "Respect process priorities",
        "Use a simple baseline",
    ],
    key="evaluation_objective",
)


if st.button("Calculate Weighted Ranking"):
    if total_weight == 0:
        st.warning("Increase at least one metric importance above zero.")
    else:
        ranking_algorithms = {
            "FCFS": lambda: fcfs(processes),
            "SJF": lambda: sjf(processes),
            "SRTF": lambda: srtf(processes),
            "Priority": lambda: priority_scheduling(processes),
            "Round Robin": lambda: round_robin(
                processes, int(quantum)
            ),
            "MLFQ": lambda: mlfq(
                processes,
                quantum1=2,
                quantum2=4,
            ),
        }

        results_by_algorithm = {}

        for name, run_algorithm in ranking_algorithms.items():
            gantt, results = run_algorithm()
            results_by_algorithm[name] = {
                "gantt": gantt,
                "results": results,
            }

        weights = {
            "waiting": waiting_weight,
            "turnaround": turnaround_weight,
            "response": response_weight,
            "context_switches": switch_weight,
        }

        # Calculate rankings BEFORE accessing them.
        rankings = rank_algorithms(
            results_by_algorithm, weights
        )

        ranking_df = pd.DataFrame(rankings)

        st.subheader("Ranked Algorithms")
        st.dataframe(
            ranking_df,
            use_container_width=True,
            hide_index=True
        )

        if rankings:
            best_algorithm = rankings[0]["Algorithm"]

            st.success(
                f"Best match for these weights: {best_algorithm} "
                f'(score: {rankings[0]["Score"]:.4f})'
            )

            recommended, reason, analysis = recommend_algorithm(
                processes, evaluation_objective
            )

            st.subheader("Recommendation Evaluation")
            st.write(f"**Selected objective:** {evaluation_objective}")
            st.write(f"**Workload-aware recommendation:** {recommended}")
            st.write(f"**Reason:** {reason}")
            st.write(f"**Best algorithm by weighted score:** {best_algorithm}")

            algorithm_names = {
                "FCFS": "FCFS",
                "SJF": "SJF",
                "SJF (Non-preemptive)": "SJF",
                "SRTF": "SRTF",
                "SRTF (Preemptive)": "SRTF",
                "Priority": "Priority",
                "Priority (Non-preemptive)": "Priority",
                "Round Robin": "Round Robin",
            }

            if algorithm_names.get(recommended, recommended) == best_algorithm:
                st.success(
                    "The workload-aware recommendation matches "
                    "the highest-ranked algorithm."
                )
            else:
                st.info(
                    "The recommendation differs from the weighted "
                    "ranking. Compare the selected objective and "
                    "metric weights to understand the difference."
                )



st.divider()
st.header("Workload-Aware Recommendation")

objective = st.selectbox(
    "What is your primary scheduling objective?",
    [
        "Minimize average waiting time",
        "Improve responsiveness",
        "Respect process priorities",
        "Use a simple baseline"
    ]
)

if st.button("Recommend an Algorithm"):
    recommendation, reason, analysis = recommend_algorithm(
        processes, objective
    )

    st.success(f"Recommended algorithm: {recommendation}")
    st.write(reason)

    st.subheader("Workload Characteristics")
    st.json(analysis)


st.divider()
st.header("Batch Workload Evaluation")

st.write(
    "Evaluate the scheduling algorithms across multiple generated "
    "workloads and measure recommendation agreement."
)

batch_count = st.slider(
    "Number of workloads to evaluate",
    min_value=5,
    max_value=50,
    value=10,
    step=5,
    key="batch_count",
)

batch_process_count = st.slider(
    "Processes per workload",
    min_value=3,
    max_value=10,
    value=5,
    key="batch_process_count",
)

batch_objective = st.selectbox(
    "Recommendation objective for batch evaluation",
    [
        "Minimize average waiting time",
        "Improve responsiveness",
        "Respect process priorities",
        "Use a simple baseline",
    ],
    key="batch_objective",
)

if st.button("Run Batch Evaluation", type="primary"):
    import random

    rng = random.Random(42)
    workloads = []

    # Generate reproducible workloads for fair comparisons.
    for workload_index in range(batch_count):
        workload = []

        for process_index in range(batch_process_count):
            workload.append({
                "pid": f"P{process_index + 1}",
                "arrival": rng.randint(0, 8),
                "burst": rng.randint(1, 10),
                "priority": rng.randint(1, 5),
            })

        workloads.append(workload)

    batch_weights = {
        "waiting": waiting_weight,
        "turnaround": turnaround_weight,
        "response": response_weight,
        "context_switches": switch_weight,
    }

    if sum(batch_weights.values()) == 0:
        st.warning(
            "Set at least one metric weight above zero "
            "in the Weighted Algorithm Ranking section."
        )
    else:
        batch_results, agreement_rate = evaluate_workloads(
            workloads=workloads,
            weights=batch_weights,
            objective=batch_objective,
            quantum=int(quantum),
        )

        if not batch_results.empty:
            st.subheader("Batch Evaluation Summary")

            c1, c2, c3 = st.columns(3)
            c1.metric("Workloads Evaluated", batch_count)
            c2.metric(
                "Recommendation Agreement",
                f"{agreement_rate:.1f}%"
            )
            c3.metric(
                "Total Algorithm Runs",
                len(batch_results)
            )

           
            st.subheader("Detailed Evaluation Results")
            st.dataframe(
                batch_results,
                use_container_width=True,
                hide_index=True,
            )

            # Overall performance summary across workloads
            st.subheader("Overall Algorithm Performance Summary")

            summary_df = (
                batch_results.groupby("Algorithm", as_index=False)
                .agg(
                    Mean_Waiting_Time=("Average Waiting Time", "mean"),
                    Mean_Turnaround_Time=("Average Turnaround Time", "mean"),
                    Mean_Response_Time=("Average Response Time", "mean"),
                    Mean_Context_Switches=("Context Switches", "mean"),
                    Mean_Weighted_Score=("Weighted Score", "mean"),
                )
            )

            summary_df = summary_df.rename(columns={
                "Mean_Waiting_Time": "Mean Waiting Time",
                "Mean_Turnaround_Time": "Mean Turnaround Time",
                "Mean_Response_Time": "Mean Response Time",
                "Mean_Context_Switches": "Mean Context Switches",
                "Mean_Weighted_Score": "Mean Weighted Score",
            })

            summary_df = summary_df.round(3)

            st.dataframe(
                summary_df,
                use_container_width=True,
                hide_index=True,
            )

            st.caption(
                "Values are arithmetic means across evaluated workloads. "
                "Lower values are preferable for these metrics, depending "
                "on the scheduling objective."
            )

            st.subheader("Mean Waiting Time vs Mean Response Time")

            summary_chart = px.bar(
                summary_df,
                x="Algorithm",
                y=["Mean Waiting Time", "Mean Response Time"],
                barmode="group",
                title="Average Performance Across All Workloads",
            )

            st.plotly_chart(
                summary_chart,
                use_container_width=True,
            )

            st.subheader("Average Waiting Time by Algorithm")
            waiting_summary = (
                batch_results.groupby("Algorithm")[
                    "Average Waiting Time"
                ]
                .mean()
                .reset_index()
            )


            waiting_chart = px.bar(
                waiting_summary,
                x="Algorithm",
                y="Average Waiting Time",
                title="Mean Waiting Time Across Workloads",
                text="Average Waiting Time",
            )
            st.plotly_chart(
                waiting_chart,
                use_container_width=True,
            )

            st.subheader("Recommendation Agreement by Workload")
            agreement_summary = (
                batch_results[
                    [
                        "Workload",
                        "Recommendation Matches",
                    ]
                ]
                .drop_duplicates(subset=["Workload"])
                .sort_values("Workload")
            )

            agreement_summary["Agreement (%)"] = (
                agreement_summary["Recommendation Matches"]
                .astype(int) * 100
            )

            agreement_chart = px.bar(
                agreement_summary,
                x="Workload",
                y="Agreement (%)",
                title="Did the Recommendation Match the Top-Ranked Algorithm?",
                range_y=[0, 100],
            )
            st.plotly_chart(
                agreement_chart,
                use_container_width=True,
            )

            csv_data = batch_results.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download Batch Results (CSV)",
                data=csv_data,
                file_name="cpu_scheduling_batch_evaluation.csv",
                mime="text/csv",
            )
        else:
            st.warning("No evaluation results were generated.")



st.divider()
st.header("Multi-Objective Recommendation Analysis")

st.write(
    "Compare the workload-aware recommender under different "
    "scheduling objectives using the same generated workloads."
)

if st.button("Evaluate All Recommendation Objectives"):
    import random

    rng = random.Random(42)
    objective_workloads = []

    for workload_index in range(10):
        workload = []

        for process_index in range(5):
            workload.append({
                "pid": f"P{process_index + 1}",
                "arrival": rng.randint(0, 8),
                "burst": rng.randint(1, 10),
                "priority": rng.randint(1, 5),
            })

        objective_workloads.append(workload)

    objectives = [
        "Minimize average waiting time",
        "Improve responsiveness",
        "Respect process priorities",
        "Use a simple baseline",
    ]

    weights = {
        "waiting": waiting_weight,
        "turnaround": turnaround_weight,
        "response": response_weight,
        "context_switches": switch_weight,
    }

    if sum(weights.values()) == 0:
        st.warning(
            "Set at least one metric weight above zero "
            "in the Weighted Algorithm Ranking section."
        )
    else:
        objective_rows = []
        recommendation_rows = []

        for objective in objectives:
            results_df, agreement_rate = evaluate_workloads(
                workloads=objective_workloads,
                weights=weights,
                objective=objective,
                quantum=2,
            )

            objective_rows.append({
                "Objective": objective,
                "Workloads Evaluated": results_df["Workload"].nunique(),
                "Recommendation Agreement (%)": round(
                    agreement_rate, 2
                ),
            })

            # Count recommendations once per workload.
            if not results_df.empty:
                per_workload = results_df[
                    ["Workload", "Recommended Algorithm"]
                ].drop_duplicates(subset=["Workload"])

                for _, row in per_workload.iterrows():
                    recommendation_rows.append({
                        "Objective": objective,
                        "Recommended Algorithm": row[
                            "Recommended Algorithm"
                        ],
                    })

        objective_df = pd.DataFrame(objective_rows)

        st.subheader("Agreement by Objective")
        st.dataframe(
            objective_df,
            use_container_width=True,
            hide_index=True,
        )

        objective_chart = px.bar(
            objective_df,
            x="Objective",
            y="Recommendation Agreement (%)",
            range_y=[0, 100],
            title="Recommendation Agreement Across Objectives",
            text="Recommendation Agreement (%)",
        )

        st.plotly_chart(
            objective_chart,
            use_container_width=True,
        )

        st.subheader("Recommendation Frequency by Objective")

        recommendation_df = pd.DataFrame(recommendation_rows)

        if not recommendation_df.empty:
            frequency_df = (
                recommendation_df.groupby(
                    ["Objective", "Recommended Algorithm"]
                )
                .size()
                .reset_index(name="Workload Count")
            )

            frequency_df["Percentage (%)"] = (
                frequency_df["Workload Count"]
                / len(objective_workloads) * 100
            ).round(2)

            st.dataframe(
                frequency_df,
                use_container_width=True,
                hide_index=True,
            )

            frequency_chart = px.bar(
                frequency_df,
                x="Objective",
                y="Workload Count",
                color="Recommended Algorithm",
                barmode="stack",
                title="Algorithms Recommended for Each Objective",
            )

            st.plotly_chart(
                frequency_chart,
                use_container_width=True,
            )

def mlfq(processes, quantum1=2, quantum2=4):
    """
    Three-level Multilevel Feedback Queue scheduler.

    Queue 1: Round Robin, quantum1
    Queue 2: Round Robin, quantum2
    Queue 3: FCFS

    Processes are demoted when they use their entire quantum.
    Higher-priority arrivals preempt lower-priority execution.
    """

    if quantum1 <= 0 or quantum2 <= 0:
        raise ValueError("MLFQ time quanta must be positive.")

    if not processes:
        return [], []

    # Copy process information so the original input is not modified.
    process_list = [p.copy() for p in processes]

    remaining = {p["pid"]: p["burst"] for p in process_list}
    lookup = {p["pid"]: p for p in process_list}

    # All processes initially enter the highest-priority queue.
    queues = [[], [], []]
    arrived = set()
    first_start = {}
    completion = {}
    gantt = []
    time = 0

    def add_arrivals():
        """Add newly arrived processes to Queue 1."""
        for p in sorted(
            process_list,
            key=lambda p: (p["arrival"], p["pid"])
        ):
            pid = p["pid"]
            if p["arrival"] <= time and pid not in arrived:
                queues[0].append(pid)
                arrived.add(pid)

    while len(completion) < len(process_list):
        add_arrivals()

        # If all queues are empty, advance to the next arrival.
        if not any(queues):
            pending = [
                p["arrival"]
                for p in process_list
                if p["pid"] not in arrived
            ]
            if pending:
                time = min(pending)
                add_arrivals()
                continue

        # Select the highest-priority nonempty queue.
        level = next(i for i, q in enumerate(queues) if q)
        pid = queues[level].pop(0)

        if level == 0:
            quantum = quantum1
        elif level == 1:
            quantum = quantum2
        else:
            quantum = remaining[pid]

        run_time = min(quantum, remaining[pid])

        # Execute one time unit at a time so arrivals in Queue 1
        # can preempt execution in lower-priority queues.
        executed = 0

        while executed < run_time:
            first_start.setdefault(pid, time)

            add_segment(gantt, pid, time, time + 1)

            time += 1
            executed += 1
            remaining[pid] -= 1

            if remaining[pid] == 0:
                completion[pid] = time
                break

            add_arrivals()

            # A newly arrived Queue 1 process preempts lower queues.
            if level > 0 and queues[0]:
                break

        if remaining[pid] > 0:
            if level == 0:
                # An interrupted process stays at its current level;
                # a process that exhausts its quantum is demoted.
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


