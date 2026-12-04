"""Claim/citation audit on an exact public investigation basis.

Review judgments, not automatic entailment. Independent status and source
authenticity are external attestations. No authority to promote evidence.
"""
from collections import Counter
import re
from study_fingerprint import canonical_digest
from public_review import review_basis, round_folder
from public_investigation import write_receipt
from companion_methods import load
from social_research import _checkpoint_lock

PAIR_LABELS={"SUPPORTS","PARTIAL","CONTRADICTS","UNRELATED","UNKNOWN"}
CLAIM_LABELS={"SUPPORTED","NOT_SUPPORTED","CONTRADICTED","UNKNOWN"}


def audit_packet(basis, packet):
    if packet.get("basis_sha256")!=basis["basis_sha256"]:
        raise ValueError("Audit must bind current investigation basis")
    if packet.get("execution_basis") not in {"SYNTHETIC_FIXTURE","REVIEWER_ATTESTED_PUBLIC_CAPTURE"}:
        raise ValueError("Declare audit basis")
    originals={x["source_ref"]:x for x in basis["originals"]}
    sources=packet.get("sources")
    if not isinstance(sources,list) or len(sources)>200:
        raise ValueError("Bounded source excerpts required")
    def nonblank(s): return isinstance(s,str) and bool(s.strip())
    refs={}
    for s in sources:
        ref=s.get("source_ref"); excerpt=s.get("excerpt"); locator=s.get("locator")
        if not isinstance(ref,str) or ref not in originals or ref in refs:
            raise ValueError("Use exact retrieved source references")
        if not nonblank(excerpt) or len(excerpt)>1500 or not nonblank(locator) or len(locator)>500:
            raise ValueError("Provide bounded excerpt and locator")
        capture=originals[ref].get("snapshot_capture")
        if not capture or capture["excerpt_sha256"]!=canonical_digest(excerpt) or capture["locator_sha256"]!=canonical_digest(locator):
            raise ValueError("Audit requires exact bound snapshot excerpts")
        if capture["acquisition_basis"]=="SYNTHETIC_FIXTURE" and packet["execution_basis"]!="SYNTHETIC_FIXTURE":
            raise ValueError("Synthetic excerpts cannot become observed evidence")
        refs[ref]={"source_ref":ref,"origin_ref":originals[ref]["origin_ref"],
                   "excerpt_sha256":canonical_digest(excerpt),"locator_sha256":canonical_digest(locator)}
    claims=packet.get("claims")
    if not isinstance(claims,list) or not 1<=len(claims)<=200:
        raise ValueError("Supply bounded atomic claim roster")
    claim_ids=set(); pairs=set(); roster=[]
    for c in claims:
        ident=c.get("claim_id"); text=c.get("text"); citations=c.get("citations")
        if not nonblank(ident) or not re.fullmatch(r"C[1-9][0-9]{0,8}",ident) or ident in claim_ids or not nonblank(text) or len(text)>1500:
            raise ValueError("Unique claim IDs and bounded claim text required")
        if not isinstance(citations,list) or any(not isinstance(ref,str) or ref not in refs for ref in citations) or len(set(citations))!=len(citations):
            raise ValueError("Use distinct bound citations")
        claim_ids.add(ident); pairs.update((ident,ref) for ref in citations)
        roster.append({"claim_id":ident,"claim_sha256":canonical_digest(text),"citations":citations})
    if len(pairs)>1000: raise ValueError("At most 1000 cited pairs")
    # Optional predicted entailment per exact pair. Missing predictions are
    # not negative predictions. No changing them after the roster is frozen.
    preds=packet.get("predictions",[])
    predictions={}
    for p in preds:
        key=(p.get("claim_id"),p.get("source_ref"))
        if key not in pairs or key in predictions or p.get("label") not in PAIR_LABELS:
            raise ValueError("Predictions must refer to distinct roster pairs")
        predictions[key]=p["label"]
    value={"contract":"lur-claim-audit-v1","basis_sha256":basis["basis_sha256"],
           "execution_basis":packet["execution_basis"],"sources":list(refs.values()),
           "claims":roster,"predictions":preds}
    return {**value,"audit_sha256":canonical_digest(value)},pairs,claim_ids,predictions


def score_audit(basis, packet, reviews):
    frozen,pairs,claims,predictions=audit_packet(basis,packet)
    if not isinstance(reviews,list) or len(reviews)>3:
        raise ValueError("At most two primary reviewers and one tie-breaker")
    reviewers=set(); primary=[]; tie=[]
    for review in reviews:
        ident=review.get("reviewer_id"); role=review.get("role"); kind=review.get("reviewer_kind")
        if not isinstance(ident,str) or not ident.strip() or ident in reviewers or role not in {"PRIMARY","TIE_BREAKER"} or kind not in {"HUMAN","MODEL"}:
            raise ValueError("Distinct reviewer IDs, kind and role required")
        reviewers.add(ident)
        if review.get("audit_sha256")!=frozen["audit_sha256"]:
            raise ValueError("Review differs from frozen claim/source roster")
        if not isinstance(review.get("independence_receipt_sha256"),str) or not re.fullmatch(r"sha256:[0-9a-f]{64}",review["independence_receipt_sha256"]):
            raise ValueError("Bind external independence/fixture receipt")
        def labels(rows,expected,key_fn,allowed):
            out={}
            if not isinstance(rows,list): raise ValueError("Review rows required")
            for row in rows:
                key=key_fn(row)
                if key not in expected or key in out or row.get("label") not in allowed or not isinstance(row.get("reason"),str) or not row["reason"].strip():
                    raise ValueError("Invalid or repeated judgment")
                out[key]=row["label"]
            if set(out)!=expected: raise ValueError("Review all frozen units; unknown is explicit")
            return out
        p=labels(review.get("pairs"),pairs,lambda x:(x.get("claim_id"),x.get("source_ref")),PAIR_LABELS)
        c=labels(review.get("claims"),claims,lambda x:x.get("claim_id"),CLAIM_LABELS)
        if any(c[row["claim_id"]]=="SUPPORTED" and not row["citations"] for row in frozen["claims"]):
            raise ValueError("Uncited claim cannot be supported by this citation audit")
        (primary if role=="PRIMARY" else tie).append((kind,p,c))
    if len(primary)>2 or len(tie)>1 or (tie and len(primary)!=2):
        raise ValueError("Require two primary reviews before tie-break")
    def resolve(keys,idx):
        out={}; agreements=0
        for key in keys:
            if len(primary)!=2: out[key]="UNRESOLVED"; continue
            a,b=(p[idx][key] for p in primary)
            if a==b: out[key]=a; agreements+=1
            elif tie and tie[0][idx][key] in (a,b): out[key]=tie[0][idx][key]
            else: out[key]="UNRESOLVED"
        return out,agreements/len(keys) if len(primary)==2 and keys else None
    pair_final,p_agree=resolve(pairs,1)
    claim_final,c_agree=resolve(claims,2)
    # A supported whole claim requires at least one potentially supporting
    # citation. PARTIAL permits joint support from multiple excerpts.
    for c in frozen["claims"]:
        key=c["claim_id"]
        if not c["citations"]:
            claim_final[key]="NOT_SUPPORTED"
        elif claim_final[key]=="SUPPORTED" and not any(pair_final[key,ref] in {"SUPPORTS","PARTIAL"} for ref in c["citations"]):
            claim_final[key]="UNRESOLVED"
    pc=Counter(pair_final.values()); cc=Counter(claim_final.values())
    tp=fp=tn=fn=unscored=0
    for key in pairs:
        actual=pair_final[key]; pred=predictions.get(key)
        if actual in {"UNKNOWN","UNRESOLVED"} or pred in {None,"UNKNOWN"}:
            unscored+=1; continue
        positive=actual=="SUPPORTS"; predicted=pred=="SUPPORTS"
        tp+=positive and predicted; fp+=not positive and predicted
        tn+=not positive and not predicted; fn+=positive and not predicted
    def divide(a,b): return a/b if b else None
    independent_human_attested=(packet["execution_basis"]!="SYNTHETIC_FIXTURE" and len(primary)==2
                                and all(row[0]=="HUMAN" for row in primary+tie))
    return {"contract":"lur-claim-audit-receipt-v1","frozen":frozen,
            "review_receipt_digests":[canonical_digest(r) for r in reviews],
            "review_basis":"HUMAN_INDEPENDENCE_ATTESTED_NOT_VERIFIED" if independent_human_attested else "DIAGNOSTIC_ONLY",
            "primary_count":len(primary),"tie_breaker_count":len(tie),
            "claim_counts":dict(cc),"pair_counts":dict(pc),"claim_agreement":c_agree,"pair_agreement":p_agree,
            "citation_presence":sum(bool(c["citations"]) for c in frozen["claims"])/len(claims),
            "supported_claim_coverage_lower":cc["SUPPORTED"]/len(claims),
            "supported_claim_coverage_upper":(cc["SUPPORTED"]+cc["UNKNOWN"]+cc["UNRESOLVED"])/len(claims),
            "pair_support_lower":divide(pc["SUPPORTS"],len(pairs)),
            "pair_support_upper":divide(pc["SUPPORTS"]+pc["UNKNOWN"]+pc["UNRESOLVED"],len(pairs)),
            "prediction_confusion":{"tp":tp,"fp":fp,"tn":tn,"fn":fn,"unscored":unscored,
                                    "precision":divide(tp,tp+fp),"recall":divide(tp,tp+fn)},
            "pairs":[{"claim_id":k[0],"source_ref":k[1],"label":v} for k,v in sorted(pair_final.items())],
            "claims":[{"claim_id":k,"label":v} for k,v in sorted(claim_final.items())],
            "grade_promotion":False,"decision_authority":"HUMAN",
            "limitation":"Bounded roster census, not an independently sampled population. No claim of source authenticity, semantic truth, or verified reviewer independence. Pair support and whole-claim support differ."}


def run_claim_audit(root, packet_path, review_path=None, audit_id=None, number=1):
    folder=round_folder(root,number)
    with _checkpoint_lock(folder/"investigation"):
        basis=review_basis(root,number)
        packet=load(packet_path)
        if review_path is None:
            if audit_id is not None: raise ValueError("Preview does not require receipt ID")
            frozen=audit_packet(basis,packet)[0]
            # Keep predicted labels out of the reviewer packet. Raw material is
            # returned only on this explicit local preview; receipts store hashes.
            return {**frozen,"review_packet":{"audit_sha256":frozen["audit_sha256"],
                       "sources":packet["sources"],"claims":packet["claims"]}}
        if not isinstance(audit_id,str) or not re.fullmatch(r"CA[1-9][0-9]{0,8}",audit_id):
            raise ValueError("Use a new CA<number> audit receipt ID")
        path=folder/f"claim-audit-{audit_id}.json"
        if path.exists() or path.is_symlink(): raise ValueError("Audit receipt cannot be overwritten")
        receipt=score_audit(basis,packet,load(review_path))
        write_receipt(path,receipt)
        return receipt
