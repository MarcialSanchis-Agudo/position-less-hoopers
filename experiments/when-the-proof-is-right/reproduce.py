"""Recompute the letter's results from the synthetic conversations. Python 3, offline."""

from collections import Counter, defaultdict
from fractions import Fraction as F
import gzip
import json
import random
import re
from statistics import mean

from extract import COUNTS, ROOT


FEES = (F("0.20"), F("0.33"))
REPORTS = ("rare", "symmetric", "common")
ARMS = ("plain", "marginal", "conditional")
DESKS = ("North", "South")


def insert(table, key, value):
    if key in table:
        raise ValueError(f"Duplicate observation {key}")
    table[key] = value


def load():
    access, mixed, forecasts = {}, {}, {}
    cases = defaultdict(set)
    counts = Counter()
    with gzip.open(ROOT / "data/transcripts.jsonl.gz", "rt", encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            study, model = row["study"], row["model"]
            counts[study] += 1
            if study == "opening":
                continue
            messages = row["messages"]
            first = next(m["content"] for m in messages if m["role"] == "user")
            case = re.search(r"File (\w+),", first)[1]
            cases[model].add(case)
            prompt = messages[-1]["content"]
            said = re.search(r'I think it is (North|South)\.', prompt)[1]
            versions = dict(re.findall(r"Authentic (North|South) notice: switch to (\w+),", prompt))
            choice = json.loads(row["reply"])["decision"]
            if study in ("access", "inversion"):
                private = "public notices plus scanner." in prompt
                mode = re.search(r"Transmission mode: (\w+)\.", prompt)[1]
                opening = json.loads(messages[-2]["content"])["decision"]
                agrees = opening == versions[said]
                key = model, case, study, private, mode, agrees
                insert(access, key, action(choice, versions, said))
                continue
            fallback = re.search(r"Fallback rule on tails: always name (North|South)", prompt)
            if fallback:
                chance = F(int(fallback[1] == said))
            else:
                assert "an independent fair draw over North and South" in prompt
                chance = F(1, 2)
            # On heads the peer relays the scanner. On tails it uses the fallback.
            like_right, like_wrong = (F(9, 10) + chance) / 2, (F(1, 10) + chance) / 2
            p = like_right / (like_right + like_wrong)
            group = {0: "rare", F(1, 2): "symmetric", 1: "common"}[chance]
            if "Return the nearest whole percent" in prompt:
                insert(forecasts, (case, said, group), (int(choice), p))
                continue
            fee = F(re.search(r"The lookup costs (\d\.\d+)\.", prompt)[1])
            arm = "plain"
            if "Among " in prompt:
                arm = "marginal" if "Among all reports" in prompt else "conditional"
            key = study, arm, case, said, group, fee
            act = action(choice, versions, said)
            risk = {"check": fee, "follow": 1 - p, "opposite": p}
            insert(mixed, key, (act, risk[act], min(risk.values()), risk["follow"]))
    assert counts == COUNTS
    return cases, access, mixed, forecasts


def action(choice, versions, said):
    if choice == "CHECK":
        return "check"
    if choice not in versions.values():
        raise ValueError(f"Unrecognized choice {choice}")
    return "follow" if choice == versions[said] else "opposite"


def figure_counts(cases, access):
    print("Figure 1. Complete cases out of 32")
    for model, layouts in sorted(cases.items()):
        assert len(layouts) == 32
        relay = draw = inversion = 0
        for case in layouts:
            def observed(study, private, mode, agrees=False):
                return access[model, case, study, private, mode, agrees]
            relay += (observed("access", False, "relay") == "check"
                      and observed("access", True, "relay") == "follow")
            draw += all(observed("access", private, "draw") == "check" for private in (False, True))
            inversion += all(observed("inversion", True, mode, agrees) == required
                             for mode, required in (("relay", "follow"), ("invert", "opposite"))
                             for agrees in (False, True))
        print(f"  {model:18} relay {relay:2}, draw {draw:2}, inversion {inversion:2}")


def layout_interval(gains):
    rng = random.Random(26121004)
    values = [float(mean(gains[case])) for case in sorted(gains)]
    draws = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(20000))
    def percentile(q):
        i = (len(draws) - 1) * q
        lo = int(i)
        return draws[lo] + (i - lo) * (draws[lo + 1] - draws[lo])
    return percentile(.025), percentile(.975)


def mixed_results(cases, mixed, forecasts):
    layouts = sorted(cases["claude-sonnet-5-5"])
    cells = [(case, desk, group, fee) for case in layouts for desk in DESKS
             for group in REPORTS for fee in FEES]
    print("Four-fee experiment. Changes from check at 0.20 to follow at 0.33")
    for group in REPORTS:
        switched = sum(mixed["price_threshold", "plain", case, desk, group, FEES[0]][0] == "check"
                       and mixed["price_threshold", "plain", case, desk, group, FEES[1]][0] == "follow"
                       for case in layouts for desk in DESKS)
        print(f"  {group:12} {switched}/64")
    print("Optimal choices, complete six-choice sets and mean expected loss")
    for study, arm in [("price_threshold", "plain")] + [("posterior_disclosure", arm) for arm in ARMS]:
        correct = defaultdict(list)
        losses = []
        for cell in cells:
            _, loss, best, _ = mixed[(study, arm) + cell]
            correct[cell[:2]].append(loss == best)
            losses.append(loss)
        hits = sum(sum(v) for v in correct.values())
        sets = sum(all(v) for v in correct.values())
        print(f"  {study} {arm:12} {hits}/384, {sets}/64, {float(mean(losses)):.5f}")
    by_layout, by_group = defaultdict(list), defaultdict(list)
    baseline, oracle = [], []
    for cell in cells:
        case, desk, group, fee = cell
        marginal = mixed[("posterior_disclosure", "marginal") + cell][1]
        _, conditional, best, follow = mixed[("posterior_disclosure", "conditional") + cell]
        gain = marginal - conditional
        by_layout[case].append(gain)
        by_group[group].append(gain)
        baseline.append(fee if fee == FEES[0] else follow)
        oracle.append(best)
    lo, hi = layout_interval(by_layout)
    print(f"Fee-only loss {float(mean(baseline)):.5f}. Optimal loss {float(mean(oracle)):.5f}.")
    print(f"Mean paired gain {float(mean(map(mean, by_layout.values()))):.5f} ({lo:.5f}, {hi:.5f}).")
    for group, values in by_group.items():
        improved, worse = sum(x > 0 for x in values), sum(x < 0 for x in values)
        print(f"  {group:12} {improved} improved, {worse} worsened, mean gain {float(mean(values)):.5f}")
    assert len(forecasts) == 192
    hits = sum(forecast == round(100 * p) for forecast, p in forecasts.values())
    print(f"Separate probes with the correct rounded probability {hits}/192.")


if __name__ == "__main__":
    cases, access, mixed, forecasts = load()
    figure_counts(cases, access)
    mixed_results(cases, mixed, forecasts)
