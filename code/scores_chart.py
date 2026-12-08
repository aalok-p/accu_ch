import requests
import matplotlib.pyplot as plt

SCORE_URL = "http://localhost:8000/scores.json"

def load_scores():
    return requests.get(SCORE_URL, timeout=10).json()

def average_score(rows):
    return sum(r["score"] for r in rows) / len(rows)

def draw_chart(rows, avg):
    names = [r["name"] for r in rows]
    scores = [r["score"] for r in rows]
    plt.bar(names, scores)
    plt.axhline(avg, color="red", linestyle="--", label=f"average {avg:.1f}")
    plt.xlabel("student")
    plt.ylabel("score")
    plt.title("test scores")
    plt.legend()
    plt.show()

if __name__ == "__main__":
    rows = load_scores()
    avg = average_score(rows)
    print(f"average score: {avg:.2f}")
    draw_chart(rows, avg)
