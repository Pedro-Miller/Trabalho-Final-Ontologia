#!/usr/bin/env python3
"""Extrai restrições do ReqON (OntoUML/UFO Catalog) para data/restricoes.json
e gera o catálogo completo das relações canônicas em data/restricoes_full.json."""

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ONTOLOGY_PATH = REPO_ROOT / "data" / "ontologia" / "duarte2018reqon" / "ontology.json"
STEREOTYPES_PATH = REPO_ROOT / "data" / "estereotipos_reqon.json"
OUTPUT_PATH = REPO_ROOT / "data" / "restricoes.json"
FULL_OUTPUT_PATH = REPO_ROOT / "data" / "restricoes_full.json"

CANONICAL_PACKAGES = (
    "/ReqON",
    "/ReqON/UFO-C",
    "/ReqON/UFO-A",
    "/ReqON/UFO-B",
    "/ReqON/RSRO",
    "/ReqON/GORO",
)

KEY_RELATIONS = {
    "HKY9aX6GAqACBBUT": {
        "id_regra": "R1",
        "tipo": "cardinalidade_minima",
        "regra_nl": "Todo Requirement Document deve ter pelo menos 1 Requirements Engineer responsável.",
        "erro_alvo": ["omissao"],
    },
    "H1.daX6GAqACBBSb": {
        "id_regra": "R2",
        "tipo": "cardinalidade_minima",
        "regra_nl": "Todo Requirement deve ser obtido de pelo menos 1 Requirements Stakeholder (relação derivada).",
        "erro_alvo": ["omissao"],
    },
    "HA9CSX6GAqACBBMS": {
        "id_regra": "R4",
        "tipo": "cardinalidade_exata",
        "regra_nl": "Todo Requirement Artifact deve descrever exatamente 1 Requirement (nem 0, nem 2 ou mais).",
        "erro_alvo": ["omissao", "contradicao_cardinalidade"],
    },
    "WgDdaX6GAqACBBTD": {
        "id_regra": "R5",
        "tipo": "cardinalidade_minima",
        "regra_nl": (
            "Todo Requirement Artifact deve ter pelo menos 1 Requirements Stakeholder interessado, "
            "e todo Requirements Stakeholder deve demonstrar interesse em pelo menos 1 Requirement Artifact."
        ),
        "erro_alvo": ["omissao"],
    },
    "m9btaX6GAqACBBQd": {
        "id_regra": "R6",
        "tipo": "cardinalidade_minima_maxima",
        "regra_nl": (
            "Todo Requirement Document contém pelo menos 1 Requirement Artifact; "
            "e um Requirement Artifact pertence a no máximo 1 Requirement Document."
        ),
        "erro_alvo": ["omissao", "contradicao_cardinalidade"],
    },
}


def load_elements(data):
    """Percorre model.contents (e subpacotes) coletando elementos com pacote de origem."""
    elements = {}

    def walk_pkg(pkg, path=""):
        if not isinstance(pkg, dict):
            return
        pname = pkg.get("name") or ""
        full_path = f"{path}/{pname}" if pname else path
        for item in pkg.get("contents") or []:
            if not isinstance(item, dict):
                continue
            if item.get("type") == "Package":
                walk_pkg(item, full_path)
            else:
                iid = item.get("id")
                if iid:
                    elements[iid] = {"item": item, "pkg": full_path}

    walk_pkg(data.get("model", {}), "")
    return elements


def collect_all(obj, target_type):
    """Coleta objetos de um tipo percorrendo qualquer estrutura do JSON (inclui diagrams)."""
    found = []
    if isinstance(obj, dict):
        if obj.get("type") == target_type:
            found.append(obj)
        for v in obj.values():
            found.extend(collect_all(v, target_type))
    elif isinstance(obj, list):
        for v in obj:
            found.extend(collect_all(v, target_type))
    return found


def is_canonical_pkg(pkg):
    return pkg in CANONICAL_PACKAGES


def format_relation_formal(rel_name, ends, is_derived=False, aggregation=None):
    """Constrói dinamicamente a representação formal a partir das pontas lidas do JSON."""
    parts = []
    for e in ends:
        card = e.get("cardinalidade") or "?"
        parts.append(f"{e['classe']} [{card}]")
    sig = f"{rel_name}: " + " -- ".join(parts)
    notes = []
    if is_derived:
        notes.append("derived=True")
    if aggregation and aggregation != "NONE":
        notes.append(f"aggregation={aggregation}")
    if notes:
        sig += f" ({', '.join(notes)})"
    return sig


def validate_stereotypes(elements):
    """Carrega e valida os IDs de data/estereotipos_reqon.json contra o ontology.json."""
    if not STEREOTYPES_PATH.exists():
        print(f"[AVISO] {STEREOTYPES_PATH} não encontrado.")
        return {}

    payload = json.loads(STEREOTYPES_PATH.read_text(encoding="utf-8"))
    classes = payload.get("classes", {})
    valid = 0
    missing = []
    mismatched_names = []
    for cname, meta in classes.items():
        cid = meta.get("id")
        if cid not in elements:
            missing.append((cname, cid))
            continue
        actual_name = elements[cid]["item"].get("name")
        if actual_name != cname:
            mismatched_names.append((cname, actual_name, cid))
        valid += 1

    print(
        f"[OK] Estereótipos validados: {valid}/{len(classes)} classes encontradas em ontology.json"
    )
    if missing:
        print(f"  [AVISO] Classes ausentes: {missing}")
    if mismatched_names:
        print(f"  [AVISO] Nomes divergentes: {mismatched_names}")
    return classes


def main():
    with open(ONTOLOGY_PATH, encoding="utf-8") as f:
        data = json.load(f)

    elements = load_elements(data)
    id2name = {iid: meta["item"].get("name") for iid, meta in elements.items()}
    id2pkg = {iid: meta["pkg"] for iid, meta in elements.items()}

    # Validação ativa do mapeamento de estereótipos do artigo de referência
    validate_stereotypes(elements)

    # Relações vindas APENAS de model.contents (evita duplicatas sem nome dos diagrams)
    rels_by_id = {
        iid: meta["item"]
        for iid, meta in elements.items()
        if meta["item"].get("type") == "Relation"
    }

    # Generalizações completas (specific/general)
    all_gens = {}

    def collect_gens(o):
        if isinstance(o, dict):
            if o.get("type") == "Generalization" and ("specific" in o or "general" in o):
                all_gens[o.get("id")] = o
            for v in o.values():
                collect_gens(v)
        elif isinstance(o, list):
            for v in o:
                collect_gens(v)

    collect_gens(data)

    # GeneralizationSets reais (ignorando GeneralizationSetView / refs vazias)
    gsets = [
        gs
        for gs in collect_all(data, "GeneralizationSet")
        if (gs.get("isDisjoint") is True or gs.get("isComplete") is True)
    ]

    regras = []

    # --- R1, R2, R4, R5, R6 (cardinalidades e metadados lidos dinamicamente do JSON) ---
    for rid, meta in KEY_RELATIONS.items():
        rel = rels_by_id.get(rid)
        if not rel:
            print(f"[AVISO] Relação {rid} ({meta['id_regra']}) não encontrada.")
            continue
        ends = []
        aggs = []
        for p in rel.get("properties") or []:
            pt = p.get("propertyType") or {}
            tid = pt.get("id") if isinstance(pt, dict) else None
            agg = p.get("aggregationKind") or "NONE"
            if agg != "NONE":
                aggs.append(agg)
            ends.append({
                "papel": p.get("name") or "",
                "cardinalidade": p.get("cardinality"),
                "aggregation": agg,
                "classe_id": tid,
                "classe": id2name.get(tid, tid),
                "pacote": id2pkg.get(tid, ""),
            })
        rel_name = rel.get("name") or f"(sem nome) {rid}"
        is_derived = bool(rel.get("isDerived"))
        aggregation = aggs[0] if aggs else "NONE"
        regras.append({
            "id": meta["id_regra"],
            "tipo": meta["tipo"],
            "relacao": rel_name,
            "relacao_id": rid,
            "is_derived": is_derived,
            "aggregation": aggregation,
            "regra_nl": meta["regra_nl"],
            "formal": format_relation_formal(rel_name, ends, is_derived=is_derived, aggregation=aggregation),
            "erro_alvo": meta["erro_alvo"],
            "pontas": ends,
            "fonte": id2pkg.get(rel.get("id"), "/ReqON"),
        })

    # --- R3 e demais GeneralizationSets disjuntos/completos ---
    idx_extra = 0
    seen_gs_ids = set()
    for gs in gsets:
        gs_id = gs.get("id")
        if gs_id in seen_gs_ids:
            continue
        seen_gs_ids.add(gs_id)

        gname = (gs.get("name") or "(sem nome)").strip()
        filhos = []
        seen_pairs = set()

        for ref in gs.get("generalizations") or []:
            gid = ref.get("id") if isinstance(ref, dict) else ref
            g = all_gens.get(gid)
            if not g:
                continue
            spec = g.get("specific")
            gen = g.get("general")
            if isinstance(spec, dict):
                spec = spec.get("id")
            if isinstance(gen, dict):
                gen = gen.get("id")

            pair = (spec, gen)
            if pair in seen_pairs:
                continue

            if is_canonical_pkg(id2pkg.get(spec, "")) or is_canonical_pkg(id2pkg.get(gen, "")):
                seen_pairs.add(pair)
                filhos.append({
                    "especifica": id2name.get(spec, spec),
                    "especifica_id": spec,
                    "generaliza": id2name.get(gen, gen),
                    "generaliza_id": gen,
                    "pacote": id2pkg.get(spec, ""),
                })

        if not filhos:
            continue

        nomes_filhos = [f["especifica"] for f in filhos]
        disjoint = bool(gs.get("isDisjoint"))
        complete = bool(gs.get("isComplete"))

        if "mereological" in gname.lower():
            rid = "R3"
            regra_nl = (
                "Simple Artifact e Composite Artifact são {disjoint, complete}; portanto "
                "Requirement Artifact (herda de Simple Artifact) e Requirement Document "
                "(herda de Composite Artifact) são disjuntos: uma entidade não pode ser ambos."
            )
            erro_alvo = ["contradicao_disjuncao"]
        else:
            idx_extra += 1
            rid = f"R{7 + idx_extra}"
            conj = (
                "{disjoint, complete}" if (disjoint and complete)
                else "{disjoint, incomplete}" if disjoint
                else "{complete, overlapping}"
            )
            # Evita duplicação quando o nome do GeneralizationSet já contém {disjoint, ...}
            label = gname if conj in gname else f"{gname} ({conj})"
            regra_nl = (
                f"GeneralizationSet {label} sobre {', '.join(nomes_filhos)}: "
                + ("uma instância não pode pertencer a mais de uma subclasse." if disjoint
                   else "toda instância do supertipo deve pertencer a uma das subclasses.")
            )
            erro_alvo = ["contradicao_disjuncao"] if disjoint else ["omissao_completude"]

        regras.append({
            "id": rid,
            "tipo": "disjuncao_completude",
            "relacao": gname,
            "relacao_id": gs_id,
            "regra_nl": regra_nl,
            "formal": f"disjoint={disjoint}; complete={complete}; filhos={nomes_filhos}",
            "erro_alvo": erro_alvo,
            "filhos": filhos,
            "isDisjoint": disjoint,
            "isComplete": complete,
            "fonte": "GeneralizationSet",
        })

    # --- R7a–R7e: bloco de invariantes estruturais UFO ---
    bloco_r7 = [
        {
            "id": "R7a",
            "tipo": "estrutural_ufo",
            "relacao": "Invariante de rigidez: kind não pode ser supertipo de kind",
            "relacao_id": None,
            "regra_nl": (
                "Um «kind» não pode ser supertipo (direto ou indireto) de outro «kind». "
                "Cada «kind» fornece seu próprio princípio de identidade, e identidades distintas "
                "não podem ser unificadas por especialização."
            ),
            "formal": "∀ c1, c2: kind(c1) ∧ kind(c2) ∧ c1 ≠ c2 → ¬(c2 < c1)",
            "erro_alvo": ["contradicao_estrutural"],
            "exemplo_violacao": (
                "Afirmar que 'Stakeholder' (kind) é supertipo de 'Requirement' (kind): "
                "viola R7a porque unifica dois princípios de identidade distintos."
            ),
            "fonte": "Metamodelo OntoUML/UFO; estereótipos de Duarte et al. (2018)",
        },
        {
            "id": "R7b",
            "tipo": "estrutural_ufo",
            "relacao": "Invariante de identidade: subkind precisa de provedor de identidade",
            "relacao_id": None,
            "regra_nl": (
                "Um «subkind» deve ter exatamente um provedor de identidade («kind» ou «collective») "
                "como ancestral direto ou indireto. Um «subkind» sem ancestral «kind» viola a "
                "boa-formação do modelo."
            ),
            "formal": "∀ c: subkind(c) → ∃! k: kind_or_collective(k) ∧ k ∈ ancestors(c)",
            "erro_alvo": ["contradicao_estrutural"],
            "exemplo_violacao": (
                "Afirmar que 'Functional Requirement' (subkind) não tem 'Requirement' (kind) "
                "como ancestral — viola R7b."
            ),
            "fonte": "Metamodelo OntoUML/UFO; estereótipos de Duarte et al. (2018)",
        },
        {
            "id": "R7c",
            "tipo": "estrutural_ufo",
            "relacao": "Invariante de rigidez: tipo anti-rígido não pode ser supertipo de rígido",
            "relacao_id": None,
            "regra_nl": (
                "Um tipo anti-rígido («role» ou «phase») não pode ser supertipo de um tipo "
                "rígido («kind», «subkind», «collective», «quantity», «relator»). "
                "A rigidez do subtipo deve ser compatível com a do supertipo."
            ),
            "formal": "∀ c1, c2: (role(c1) ∨ phase(c1)) ∧ rigid(c2) → ¬(c2 < c1)",
            "erro_alvo": ["contradicao_estrutural"],
            "exemplo_violacao": (
                "Afirmar que 'Requirements Engineer' (role) é supertipo de 'Stakeholder' (kind): "
                "inverte a hierarquia de rigidez — viola R7c."
            ),
            "fonte": "Metamodelo OntoUML/UFO; estereótipos de Duarte et al. (2018)",
        },
        {
            "id": "R7d",
            "tipo": "estrutural_ufo",
            "relacao": "Invariante de anti-rigidez relacional: role depende de relação fundante",
            "relacao_id": None,
            "regra_nl": (
                "Um «role» existe apenas em uma condição relacional: uma instância de um «role» "
                "especializa um supertipo rígido (ex.: 'Stakeholder') e deve participar da relação "
                "que o fundamenta (ex.: 'Requirements Stakeholder' depende de participação em "
                "'got from', 'interested in' ou 'inheres in' com 'Stakeholder Intention'/'Stakeholder Belief'; "
                "'Requirements Engineer' depende de 'responsible for' com 'Requirement Document'). "
                "Afirmar a existência de uma instância de «role» sem qualquer relação fundante viola R7d."
            ),
            "formal": "∀ x: role(x) → ∃ r: fundamenta(r, x)",
            "erro_alvo": ["contradicao_estrutural", "omissao"],
            "exemplo_violacao": (
                "Afirmar que um 'Requirements Stakeholder' existe sem participar de 'got from', "
                "'interested in' ou de intenções/crenças elicitadas — viola R7d."
            ),
            "fonte": "Metamodelo OntoUML/UFO; estereótipos de Duarte et al. (2018)",
        },
        {
            "id": "R7e",
            "tipo": "estrutural_ufo",
            "relacao": "Invariante de partição: disjunção/rigidez entre especializações irmãs",
            "relacao_id": None,
            "regra_nl": (
                "Especializações que pertencem à mesma partição ({disjoint, complete} ou "
                "{disjoint, incomplete}) não podem sobrepor-se numa instância. "
                "Ex.: 'Simple Artifact' vs 'Composite Artifact' (partição mereológica); "
                "'Information Item' vs 'Software Item' vs 'Document' (partição de natureza). "
                "Reforça R3 e R8 no nível estrutural do metamodelo."
            ),
            "formal": "∀ c1, c2: same_partition(c1, c2) ∧ disjoint(c1, c2) → ¬(∃ x: x ∈ c1 ∩ c2)",
            "erro_alvo": ["contradicao_estrutural", "contradicao_disjuncao"],
            "exemplo_violacao": (
                "Uma instância classificada simultaneamente como 'Simple Artifact' e 'Composite Artifact' "
                "ou como 'Information Item' e 'Document' — viola R7e (reforça R3 e R8)."
            ),
            "fonte": "Metamodelo OntoUML/UFO; GeneralizationSets do ReqON",
        },
    ]

    regras.extend(bloco_r7)

    # Ordena R1..Rn, R7a..R7e
    def sort_key(r):
        rid = r["id"][1:]
        if rid.isdigit():
            return (int(rid), "")
        if len(rid) >= 2 and rid[:-1].isdigit():
            return (int(rid[:-1]), rid[-1])
        return (999, rid)

    regras.sort(key=sort_key)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(regras, f, ensure_ascii=False, indent=2)

    # --- Catálogo completo das relações do pacote canônico (+ subpacotes UFO/RSRO/GORO) ---
    full = []
    truncated = []
    for rid, rel in rels_by_id.items():
        ends = []
        for p in rel.get("properties") or []:
            pt = p.get("propertyType") or {}
            tid = pt.get("id") if isinstance(pt, dict) else None
            if not is_canonical_pkg(id2pkg.get(tid, "")):
                continue
            ends.append({
                "papel": p.get("name") or "",
                "cardinalidade": p.get("cardinality"),
                "aggregation": p.get("aggregationKind") or "NONE",
                "classe_id": tid,
                "classe": id2name.get(tid, tid),
                "pacote": id2pkg.get(tid, ""),
            })
        if ends:
            entry = {
                "relacao": rel.get("name") or f"(sem nome) {rid}",
                "relacao_id": rid,
                "is_derived": bool(rel.get("isDerived")),
                "pacote": id2pkg.get(rid, ""),
                "pontas": ends,
            }
            full.append(entry)
            if len(ends) != 2:
                truncated.append((entry["relacao"], rid, len(ends)))

    with open(FULL_OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(full, f, ensure_ascii=False, indent=2)

    print(f"[OK] {len(regras)} restrições curadas -> {OUTPUT_PATH}")
    for r in regras:
        print(f"  - {r['id']}: [{r['tipo']}] {r['relacao']}")
    print(f"[OK] {len(full)} relações do pacote canônico -> {FULL_OUTPUT_PATH}")
    if truncated:
        print(f"[AVISO] Relações com != 2 pontas: {truncated}")
    else:
        print("[OK] Todas as relações canônicas possuem exatamente 2 pontas.")


if __name__ == "__main__":
    main()
