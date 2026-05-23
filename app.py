from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

def compute_rpw(tasks, times, successors):
    def all_successors(task, succ_map, memo={}):
        if task in memo:
            return memo[task]
        result = set(succ_map.get(task, []))
        for s in list(result):
            result |= all_successors(s, succ_map, memo)
        memo[task] = result
        return result

    memo = {}
    rpw = {}
    for t in tasks:
        succs = all_successors(t, successors, memo)
        rpw[t] = times[t] + sum(times[s] for s in succs)
    return rpw


def rpw_balance(n_tasks, times, predecessors, cycle_time):
    tasks = list(times.keys())

    successors = {t: [] for t in tasks}
    for t, preds in predecessors.items():
        for p in preds:
            successors[p].append(t)

    rpw = compute_rpw(tasks, times, successors)
    ranked = sorted(tasks, key=lambda t: (-rpw[t], t))

    assigned = set()
    stations = []
    station_num = 0

    while len(assigned) < len(tasks):
        station_num += 1
        station_tasks = []
        station_time = 0

        for task in ranked:
            if task in assigned:
                continue
            preds_ok = all(p in assigned for p in predecessors.get(task, []))
            if not preds_ok:
                continue
            if station_time + times[task] <= cycle_time:
                station_tasks.append(task)
                station_time += times[task]
                assigned.add(task)

        if not station_tasks:
            for task in ranked:
                if task in assigned:
                    continue
                preds_ok = all(p in assigned for p in predecessors.get(task, []))
                if preds_ok:
                    station_tasks.append(task)
                    station_time += times[task]
                    assigned.add(task)
                    break

        idle_time = cycle_time - station_time
        stations.append({
            "station": station_num,
            "tasks": station_tasks,
            "station_time": round(station_time, 4),
            "idle_time": round(idle_time, 4),
        })

    n_stations = len(stations)
    total_task_time = sum(times.values())
    total_idle = sum(s["idle_time"] for s in stations)
    efficiency = (total_task_time / (n_stations * cycle_time)) * 100 if n_stations > 0 else 0
    balance_delay = 100 - efficiency

    rpw_table = [{"task": t, "rpw": round(rpw[t], 4), "rank": ranked.index(t) + 1} for t in tasks]
    rpw_table.sort(key=lambda x: x["rank"])

    return {
        "stations": stations,
        "rpw_table": rpw_table,
        "n_stations": n_stations,
        "cycle_time": cycle_time,
        "total_task_time": round(total_task_time, 4),
        "total_idle": round(total_idle, 4),
        "efficiency": round(efficiency, 2),
        "balance_delay": round(balance_delay, 2),
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/balance", methods=["POST"])
def balance():
    data = request.get_json()
    n_tasks = 10
    cycle_time = float(data["cycle_time"])

    times = {}
    predecessors = {}
    for i in range(1, n_tasks + 1):
        t_key = str(i)
        times[i] = float(data["times"][t_key])
        raw_preds = data["predecessors"].get(t_key, [])
        predecessors[i] = [int(p) for p in raw_preds if p != ""]

    result = rpw_balance(n_tasks, times, predecessors, cycle_time)
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
