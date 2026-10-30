"""Generate report-only PNG assets from an explicitly synthetic cohort.

This module never imports or changes the application's detection/API modules.
The Word document remains the source for text, captions and typography.
"""

import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
COLORS = ["#27618b", "#c7842d", "#48805c", "#94639c", "#7c8088"]


def load_data():
    data = json.loads((HERE / "example_data.json").read_text(encoding="utf-8"))
    keys = [ext["key"] for ext in data["extensions"]]
    identities = [(ext["platform"], ext["id"]) for ext in data["extensions"]]
    if len(set(keys)) != len(keys) or len(set(identities)) != len(identities):
        raise ValueError("Duplicate extension key or platform/ID")
    user_ids = [user["id"] for user in data["users"]]
    if len(set(user_ids)) != len(user_ids) or data["target_user"] not in user_ids:
        raise ValueError("Duplicate users or missing target user")
    if len(user_ids) < 2:
        raise ValueError("A comparison cohort is required")
    for user in data["users"]:
        if not set(user["extensions"]) <= set(keys):
            raise ValueError("Unknown extension in synthetic cohort")
    return data


def summarize(data):
    # One occurrence per user, independent of repeated profiles or versions.
    users = {u["id"]: set(u["extensions"]) for u in data["users"]}
    counts = Counter(key for extensions in users.values() for key in extensions)
    target = users[data["target_user"]]
    others = set().union(*(s for uid, s in users.items() if uid != data["target_user"]))
    return counts, target, others


def save(fig, name, alt):
    fig.savefig(ASSETS / name, dpi=220, facecolor="white", metadata={"Description": alt})
    plt.close(fig)


def boxes(name, labels, subtitle, alt):
    fig, ax = plt.subplots(figsize=(7.8, 2.2))
    ax.set(xlim=(0, 10), ylim=(0, 3))
    ax.axis("off")
    for i, label in enumerate(labels):
        x = 0.12 + i * 2.5
        ax.add_patch(FancyBboxPatch((x, 1), 2.12, 1.3, boxstyle="round,pad=0.05", edgecolor=COLORS[0], facecolor="#f1f6fa"))
        ax.text(x + 1.06, 1.65, label, ha="center", va="center", fontsize=13)
        if i < 3:
            ax.annotate("", xy=(x + 2.48, 1.65), xytext=(x + 2.17, 1.65), arrowprops={"arrowstyle": "->", "color": COLORS[0], "lw": 1.8})
    ax.text(5, .35, subtitle, ha="center", va="center", fontsize=11)
    fig.subplots_adjust(left=.01, right=.99, top=.98, bottom=.02)
    save(fig, name, alt)


def generate():
    ASSETS.mkdir(exist_ok=True)
    data = load_data()
    counts, target, others = summarize(data)
    # Figure labels use the existing document family; PNG rendering uses the
    # available metric-compatible face if the licensed font is not installed.
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif"], "font.size": 13})
    boxes("architecture.png", ["User", "Detection Hook", "API", "Report"],
          "main.py / scanner.py  →  reporter.py  →  server_dashboard.py",
          "User → Detection Hook → API → Report; ánh xạ các module hiện có, không phải hook trình duyệt mới.")
    boxes("policy_workflow.png", ["Metadata", "Whitelist", "Trạng thái", "Xác minh"],
          "Quy trình đề xuất; whitelist chưa được nạp trong scanner hiện tại.",
          "Thiết kế đề xuất: đọc metadata, đối chiếu whitelist, ghi trạng thái và xác minh thủ công.")

    fig, ax = plt.subplots(figsize=(7.8, 3.4))
    ax.set(xlim=(-.2, 8), ylim=(-.2, 3.6), aspect="equal")
    ax.axis("off")
    ax.add_patch(Circle((2.7, 1.65), 1.55, color=COLORS[0], alpha=.30))
    ax.add_patch(Circle((4.7, 1.65), 1.55, color=COLORS[1], alpha=.30))
    for x, y, text in [(2.0, 1.65, f"Chỉ U0\n{len(target - others)}"), (3.7, 1.65, f"Chung\n{len(target & others)}"), (5.5, 1.65, f"Chỉ nhóm\n{len(others - target)}"), (1.8, 3.32, "A: U0 (1 người)"), (5.7, 3.32, "B: U1–U3 (3 người)")]:
        ax.text(x, y, text, ha="center", va="center", fontsize=13)
    fig.subplots_adjust(left=.02, right=.98, top=.97, bottom=.02)
    save(fig, "venn.png", "Venn minh họa: riêng U0 có 1 extension, giao với nhóm có 2, riêng nhóm có 2; diện tích vòng tròn không theo tỷ lệ.")

    ranked = sorted(data["extensions"], key=lambda e: (-counts[e["key"]], e["key"]))
    names = [e["name"].replace(" (nhãn minh họa)", "") for e in ranked]
    values = [counts[e["key"]] for e in ranked]
    total = sum(values)
    fig, ax = plt.subplots(figsize=(7.8, 3.7))
    wedges, _, _ = ax.pie(values, startangle=90, colors=COLORS, autopct=lambda pct: f"{pct:.0f}%", textprops={"fontsize": 13}, wedgeprops={"edgecolor": "white"}, pctdistance=.7)
    ax.legend(wedges, [f"{n}: {v}/{total}" for n, v in zip(names, values)], loc="center left", bbox_to_anchor=(.98, .5), frameon=False, fontsize=13)
    ax.set_aspect("equal")
    fig.subplots_adjust(left=.01, right=.64, top=.97, bottom=.03)
    save(fig, "pie.png", "Tỷ trọng 10 lượt người–extension giả lập: Python 30%; C/C++, Java, Chrome A mỗi loại 20%; Chrome B 10%.")

    fig, ax = plt.subplots(figsize=(7.8, 3.9))
    ax.bar(range(len(values)), values, color=COLORS, width=.6)
    for i, v in enumerate(values):
        ax.text(i, v + .12, f"{v}/{len(data['users'])} ({v / len(data['users']):.0%})", ha="center", fontsize=13)
    ax.set_xticks(range(len(values)), [n.replace("Extension Pack for Java", "Java Pack").replace("Chrome ", "Chrome\n") for n in names])
    ax.set(ylim=(0, len(data["users"]) + .65), ylabel="Số người dùng giả lập", xlabel="Extension (N = 4 người, gồm U0)")
    ax.set_yticks(range(len(data["users"]) + 1))
    ax.spines[["top", "right"]].set_visible(False)
    fig.subplots_adjust(left=.12, right=.98, top=.95, bottom=.24)
    save(fig, "bar.png", "Top 5 minh họa trên 4 người: Python 3; C/C++, Java và Chrome A 2; Chrome B 1. Tỷ lệ được tính trên số người, khác mẫu số của biểu đồ tròn.")

    for i, ext in enumerate(data["extensions"]):
        fig, ax = plt.subplots(figsize=(1.3, 1.3))
        ax.set(xlim=(0, 1), ylim=(0, 1))
        ax.axis("off")
        ax.add_patch(FancyBboxPatch((.05, .05), .9, .9, boxstyle="round,pad=0.02,rounding_size=.14", facecolor=COLORS[i], edgecolor="none"))
        ax.text(.5, .5, ext["icon"], ha="center", va="center", color="white", fontsize=26)
        fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
        save(fig, f"icon_{ext['key']}.png", f"Placeholder {ext['name']}; tác giả tự vẽ, không phải logo chính thức.")
    print(f"Generated 10 PNG figures; N={len(data['users'])}, total occurrences={total}, Venn={len(target-others)}/{len(target&others)}/{len(others-target)}")


if __name__ == "__main__":
    generate()
