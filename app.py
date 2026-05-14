from flask import Flask, jsonify, render_template
import csv
import math
from collections import Counter

app = Flask(__name__)

DATA_FILE = "data.csv"

def load_data():
    rows = []
    with open(DATA_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows

def parse_numeric(values):
    """Returns list of (value_or_NA) keeping NA as string."""
    result = []
    for v in values:
        v = v.strip()
        if v == "" or v.upper() == "NA":
            result.append("NA")
        else:
            result.append(float(v))
    return result

def compute_numeric_stats(values_raw):
    """
    values_raw: list of floats or "NA"
    Returns dict with freq tables and descriptive stats.
    """
    # Separate numeric and NA
    numeric = [v for v in values_raw if v != "NA"]
    na_count = values_raw.count("NA")

    # ----- Frequency table using bins -----
    if not numeric:
        return {}

    mn, mx = min(numeric), max(numeric)
    num_bins = 6
    bin_width = (mx - mn) / num_bins if mx != mn else 1

    bins = []
    for i in range(num_bins):
        lo = mn + i * bin_width
        hi = mn + (i + 1) * bin_width
        label = f"{lo:.1f}-{hi:.1f}"
        count = sum(1 for v in numeric if lo <= v < hi) if i < num_bins - 1 else sum(1 for v in numeric if lo <= v <= hi)
        bins.append({"label": label, "count": count})

    # Add NA bin if any
    if na_count > 0:
        bins.append({"label": "NA", "count": na_count})

    total = len(values_raw)
    # Absolute frequencies
    abs_freq = [b["count"] for b in bins]
    labels = [b["label"] for b in bins]

    # Relative frequencies (%)
    rel_freq = [round(c / total * 100, 2) for c in abs_freq]

    # Accumulated frequencies (only over numeric bins, NA excluded from accumulation)
    acc_freq = []
    acc = 0
    for b in bins:
        if b["label"] != "NA":
            acc += b["count"]
            acc_freq.append(acc)
        else:
            acc_freq.append(None)  # NA bin has no accumulation

    # Descriptive stats (ignoring NA)
    sorted_num = sorted(numeric)
    n = len(sorted_num)
    mean = round(sum(sorted_num) / n, 3) if n else None
    if n % 2 == 1:
        median = sorted_num[n // 2]
    else:
        median = round((sorted_num[n // 2 - 1] + sorted_num[n // 2]) / 2, 3)

    # Mode: most common bin label
    freq_counter = Counter()
    for v in numeric:
        idx = min(int((v - mn) / bin_width), num_bins - 1)
        freq_counter[bins[idx]["label"]] += 1
    mode_bin = freq_counter.most_common(1)[0][0] if freq_counter else None

    return {
        "labels": labels,
        "abs_freq": abs_freq,
        "rel_freq": rel_freq,
        "acc_freq": acc_freq,
        "mean": mean,
        "median": median,
        "mode_bin": mode_bin,
        "na_count": na_count,
        "total": total,
    }

def compute_categorical_stats(values_raw):
    """For color column."""
    counter = Counter(v if v.strip() != "" else "NA" for v in values_raw)
    labels = list(counter.keys())
    counts = [counter[l] for l in labels]
    total = sum(counts)
    rel_freq = [round(c / total * 100, 2) for c in counts]
    mode = counter.most_common(1)[0][0]

    return {
        "labels": labels,
        "abs_freq": counts,
        "rel_freq": rel_freq,
        "mode": mode,
        "total": total,
    }

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/stats")
def stats():
    rows = load_data()

    peso_raw = parse_numeric([r["peso"] for r in rows])
    altura_raw = parse_numeric([r["altura"] for r in rows])
    velocidad_raw = parse_numeric([r["velocidad"] for r in rows])
    color_raw = [r["color"].strip() if r["color"].strip() != "" else "NA" for r in rows]

    return jsonify({
        "peso": compute_numeric_stats(peso_raw),
        "altura": compute_numeric_stats(altura_raw),
        "velocidad": compute_numeric_stats(velocidad_raw),
        "color": compute_categorical_stats(color_raw),
    })

if __name__ == "__main__":
    app.run(debug=True)