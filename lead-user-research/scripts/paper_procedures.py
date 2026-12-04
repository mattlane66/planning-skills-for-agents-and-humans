"""Paper-located search procedures and transparent measurement adaptations."""
from __future__ import annotations
import math
import random
import re
import statistics as st
from collections import Counter
from need_ensemble import huang_need_vote
from paulus_cfa import paulus_reflective_cfa
from paulus_diagnostics import paulus_discriminant_validity
from paulus_pls import paulus_repeated_indicator_pls
from paulus_structural import paulus_proxy_structural
from paulus_extreme_groups import paulus_extreme_groups
from paulus_ancova import paulus_wtp_ancova
from paulus_inventory import paulus_inventory_comparison
from paulus_two_stage import paulus_two_stage_pls
from rskc_reference import robust_sparse_need_clusters
from fang_screening import fang_candidate_screening
from quantitative_extensions import num
from source_search import item_total_selection, pyramiding_policy_comparison, pyramiding_reputation


def pyramiding_replay(request):
    """Von Hippel, Franke & Prügl (2009), sections 4.4–4.5: fixed referral roster.

    Known targets are retrospective labels, never available to a live search.
    Distinguish full parallel screening from sequential random screening.
    """
    refs=request["referrals"]; targets=set(request["targets"])
    if not isinstance(refs,dict) or not refs or any(not isinstance(k,str) or not k for k in refs):
        raise ValueError("Explicit closed roster required")
    if not targets or not targets<=set(refs) or any(v is not None and v not in refs for v in refs.values()):
        raise ValueError("Targets and referrals must belong to roster")
    draws,seed=request["draws"],request["seed"]
    if type(draws) is not int or not 1<=draws<=100000 or type(seed) is not int or len(refs)*draws>10000000:
        raise ValueError("Bounded roster x draws and explicit seed required")
    rng=random.Random(seed)
    n=len(refs); costs=[]; unique=[]; confirms=0
    for _ in range(draws):
        remaining=set(refs); contacts=0
        while remaining:
            node=rng.choice(sorted(remaining))
            while node in remaining:
                remaining.remove(node); contacts+=1
                nxt=refs[node]
                if node in targets:
                    # Paper adds a check if target does not nominate itself.
                    confirmation=int(nxt is not None and nxt!=node)
                    confirms+=confirmation
                    unique.append(contacts)
                    costs.append(contacts+confirmation)
                    break
                node=nxt
            else:
                continue
            break
    return {"roster_n":n,"target_n":len(targets),"draws":draws,"seed":seed,
            "mean_unique_contacts":st.mean(unique),"mean_contacts_with_confirmation":st.mean(costs),
            "contact_sd":st.stdev(costs) if draws>1 else None,
            "confirmation_fraction":confirms/draws,
            "full_parallel_screening_contacts":n,"sequential_random_expected_contacts":(n+1)/(len(targets)+1),
            "ratio_to_full_screening":st.mean(costs)/n,
            "note":"Fixed observed referral roster, known target labels and random restarts. Not a live search stopping oracle."}


def innovation_filter(request):
    """Transparent approximation of von Hippel & Kaulartz Table 3, steps 2a/2b.

    Supply domain-specific semantic expansion terms. Sentence/window regex is
    an explicit approximation; original Descartes corpus and tokenizer differ.
    """
    terms=request["innovation_terms"]
    pronouns=request.get("first_person",["i","me","my","myself","we","us","our","ourselves"])
    window=request["max_token_gap"]
    if type(window) is not int or window<0 or window>100:
        raise ValueError("Declare bounded token gap")
    def tokenize(s): return re.findall(r"\b[\w]+\b",s.casefold(),flags=re.UNICODE)
    def patterns(items):
        if not isinstance(items,list) or not items or any(not isinstance(x,str) or not tokenize(x) for x in items):
            raise ValueError("Supply nonempty semantic terms")
        return sorted(set(tuple(tokenize(x)) for x in items))
    ip,fp=patterns(terms),patterns(pronouns)
    def spans(tokens,patterns):
        return [(i,i+len(p)-1) for p in patterns for i in range(len(tokens)-len(p)+1)
                if tuple(tokens[i:i+len(p)])==p]
    seen=set(); stage1=[]; stage2=[]; counts=Counter()
    for row in request["rows"]:
        key,body=row["id"],row["text"]
        if not isinstance(key,str) or not key or key in seen or not isinstance(body,str):
            raise ValueError("Unique IDs and textual originals required")
        seen.add(key); innovation=False; first=False
        for sentence in re.split(r"[.!?\n]+",body):
            t=tokenize(sentence); a=spans(t,ip); b=spans(t,fp)
            innovation|=bool(a)
            if any(max(0,x0-y1-1,y0-x1-1)<=window for x0,x1 in a for y0,y1 in b):
                first=True
        if innovation: stage1.append(key)
        if first: stage2.append(key)
        counts["input"]+=1
    return {"input_n":counts["input"],"innovation_concept_ids":stage1,
            "first_person_innovation_ids":stage2,"requires_original_expert_review":True,
            "note":"Routing only; negation, quotation, commercial promotion and missed paraphrases require audit."}


def indexed_interest(request):
    """Common-benchmark search-index ratios and dated post frequencies.

    Comparable within the same query geography/time and denominator only.
    No conversion of index ratios into counts or adoption.
    """
    rows=request["rows"]; seen=set(); out=[]
    for row in rows:
        key=(row["term"],row["period"],row["comparison_id"])
        if any(not isinstance(x,str) or not x for x in key) or key in seen:
            raise ValueError("Unique term/period/comparison required")
        seen.add(key); value,benchmark=map(num,(row["index"],row["benchmark_index"]))
        posts=row["posts"]
        if not 0<=value<=100 or not 0<=benchmark<=100 or type(posts) is not int or posts<0:
            raise ValueError("Invalid index or post count")
        out.append({"term":key[0],"period":key[1],"comparison_id":key[2],
                    "relative_search_index":value/benchmark if benchmark else None,"posts":posts})
    return {"rows":out,"note":"Separate search and posting signals; do not sum overlapping terms or infer demand."}


def reflective_measurement(request):
    """Standardized reflective measurement diagnostics; not a fitted hierarchical PLS model."""
    facets=request["loadings"]; result={}
    if not isinstance(facets,dict) or not facets: raise ValueError("Declare facet loadings")
    for f,values in facets.items():
        a=[num(v) for v in values]
        if len(a)<2 or any(not -1<=v<=1 for v in a): raise ValueError("Standardized loadings required")
        # Standardized indicators with uncorrelated measurement error.
        error=sum(1-v*v for v in a); total=sum(a)**2+error
        result[f]={"ave":sum(v*v for v in a)/len(a),"composite_reliability":sum(a)**2/total if total else None,
                   "items":len(a)}
    return {"facets":result,"note":"Reflective first-order indicators only, uncorrelated errors assumed. Do not apply alpha/AVE to formative higher levels."}


OPERATIONS={"pyramiding_replay":pyramiding_replay, "huang_need_vote":huang_need_vote,
            "paulus_reflective_cfa":paulus_reflective_cfa,
            "paulus_discriminant_validity":paulus_discriminant_validity,
            "paulus_repeated_indicator_pls":paulus_repeated_indicator_pls,
            "paulus_proxy_structural":paulus_proxy_structural,
            "paulus_extreme_groups":paulus_extreme_groups,
            "paulus_wtp_ancova":paulus_wtp_ancova,
            "paulus_inventory_comparison":paulus_inventory_comparison,
            "paulus_two_stage_pls":paulus_two_stage_pls,
            "robust_sparse_need_clusters":robust_sparse_need_clusters,
            "fang_candidate_screening":fang_candidate_screening,
            "pyramiding_policy_comparison":pyramiding_policy_comparison,
            "pyramiding_reputation":pyramiding_reputation, "item_total_selection":item_total_selection,"innovation_filter":innovation_filter,
            "indexed_interest":indexed_interest,"reflective_measurement":reflective_measurement}
