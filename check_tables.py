"""Rebuild all eight main tables from numeric data and check the manuscript display values."""
from pathlib import Path
import re
import sys
import pandas as pd
import numpy as np

def load(base, name):
    return pd.read_csv(base / (name + ".csv"))

def decomposition(t):
    """Two-order average of within-offset ownership and rate changes."""
    years = []
    for year in [2017, 2023]:
        x = t[t.y == year].sort_values("age")
        assert list(x.age) == [2, 3, 4, 5]
        pairs = x[["answers_silent","answers_active","upvotes_silent","upvotes_active"]].to_numpy().T
        a, b, u, v = pairs
        years.append(((u+v)/(u+v).sum(), a/(a+b), (u/a)/(v/b), u/(u+v)))
    (w0, a0, r0, s0), (w1, a1, r1, s1) = years
    x = a1*r0/(1-a1+a1*r0)
    y = a0*r1/(1-a0+a0*r1)
    stock = ((w1+w0)/2) @ ((x-s0+s1-y)/2)
    rate = ((w1+w0)/2) @ ((y-s0+s1-x)/2)
    mix = (w1-w0) @ ((s1+s0)/2)
    start, end = w0 @ s0, w1 @ s1
    assert abs(end-start-mix-stock-rate) < 1e-12
    return 100*np.array([start, end, end-start, mix, stock, rate])

def top(g, k, restricted):
    """Fractional inclusion at the tie boundary, by prior score."""
    n = g.m if restricted else g.n
    prefix = "p_" if restricted else "u_"
    take = np.clip((k - (n.cumsum()-n))/n.clip(lower=1), 0, 1)
    assert abs(take @ n - k) < 1e-6
    return tuple(take @ g[prefix + v] for v in ("votes", "positive"))

def tables(root):
    base = root / "legacy_study"
    data = base / "results"
    audit = base / "audit/results"
    rank = base / "ist_review/results"
    t = [[] for _ in range(8)]
    def number(x): return f"{x:,.0f}"
    def pct(x): return f"{x:.2f}"
    def signed(x): return pct(x).replace("-", "−")
    names = {"stackoverflow":"Stack Overflow", "softwareengineering":"Software Eng.", "codereview":"Code Review"}
    ledger = load(data, "ledger").merge(load(data, "annual"), on="y", validate="1:1")
    def counts(x):
        return [x.y,number(x.upvotes),number(x.silent_up),pct(100*x.silent_up/x.upvotes),
                number(x.owners),number(x.recognized),pct(100*x.recognized/x.owners)]
    for x in ledger.itertuples():
        t[0].append(counts(x))
    age = load(data, "age_rates")
    for x in age[age.y.isin([2014,2023])].itertuples():
        t[1].append([x.y,x.age,pct(100*x.alpha),f"{x.gs:.3f}",f"{x.ga:.3f}",pct(100*x.rk)])
    for x in load(data,"portfolios_expanded").itertuples():
        if x.y in (2014,2023):
            t[2].append([x.y,["1","2–9","10–99","100+"][x.bin-1],number(x.owners),
                         pct(x.rec_pct),pct(x.return_pct),pct(x.credit_pct)])
    ext, ext_age = load(data,"external"), load(data,"external_ages")
    for key, name in names.items():
        annual = ledger if key=="stackoverflow" else ext[ext.site==key]
        for x in annual[annual.y.isin([2017,2023])].itertuples():
            t[3].append([name]+counts(x))
        values = decomposition(age if key=="stackoverflow" else ext_age[ext_age.site==key])
        t[4].append([name]+[pct(v) for v in values])
    scores = load(rank,"scores")
    for yr, g in scores[scores.site=="stackoverflow"].groupby("yr"):
        g = g.sort_values("prior_votes", ascending=False)
        for k in ([1000,10000,100000] if yr==2023 else [10000]):
            u, pu = top(g,k,False)
            p, pp = top(g,k,True)
            t[5].append([yr,number(k),number(u),number(p),pct(100*(1-p/u)),number(pu),number(pp)])
    external = load(audit,"site_lists")
    for key, g in external[external.budget==1000].groupby("site"):
        for target, label in [("upvotes","Upvotes"),("edited","Any revision"),("other_editor","Other editor")]:
            x = g.pivot(index="year", columns="rule", values=target)
            assert len(x)==7 and not x.isna().any().any()
            u, p = x["all"].sum(), x["posted"].sum()
            wins = sum(x["all"] > x["posted"] + 1e-7)
            t[6].append([names[key],label,f"{u:,.2f}",f"{p:,.2f}",signed(100*(1-p/u)),f"{wins}/{len(x)}"])
    summary = load(rank, "comparison_summary")
    for key,name in names.items():
        for x in summary[(summary.site==key)&(summary.outcome=="votes")].sort_values("budget").itertuples():
            fixed = x.budget=="fixed"
            places = number(x.min_k) if fixed else number(x.min_k)+"–"+number(x.max_k)
            t[7].append([name,"Fixed" if fixed else "0.1%",places,signed(x.pct_U),signed(x.pct_R),signed(x.pct_S)])
    return t

def check(root, reference):
    blocks = re.findall(r"(?m)(?:^\|.*\|\n)+",reference.read_text(encoding="utf-8"))
    actual = tables(root)
    assert len(blocks) == len(actual) == 8
    for i, (block, rows) in enumerate(zip(blocks,actual), 1):
        printed = block.splitlines()[2:]
        assert len(rows)==len(printed), f"Table {i} row count"
        for j,(row,ref) in enumerate(zip(rows,printed),1):
            line = "|"+"|".join(map(str,row))+"|"
            assert line==ref, f"Table {i}, row {j}\n{line}\nExpected {ref}"
    print(f"Verified {len(blocks)} tables and {sum(map(len,actual))} data rows at printed precision.")
    a = root/"legacy_study"
    agreement = load(a/"audit/results","confusion").set_index("status_a")
    assert agreement.to_numpy().sum()==180 and sum(agreement.loc[k,k] for k in agreement.index)==169
    results = load(a/"ist_review/results","comparisons")
    fixed = results[(results.budget=="fixed") & (results.outcome=="votes")]
    assert len(fixed)==23 and (fixed.U>fixed.P).all()
    linked = load(a/"field/results","linked_results")
    assert linked[linked.source=="mr"].verified.sum()==17
    trace = load(a/"field/results","trace_coverage")
    top_two = trace[(trace.source=="mr") & trace.budget.isin([1000,10000])]
    assert len(top_two)==4 and (top_two.completed==0).all()
    print("Verified 169/180 initial AI agreements, 23 site-years and 17 linked merged requests.")

if __name__ == "__main__":
    if not __debug__:
        sys.exit("Enable assertions to verify the tables.")
    root = Path(__file__).resolve().parent
    check(root, root/"paper_tables.md")
