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

# O verbo e a orientação são curados. O modelo fornece os dois limites.
KEY_RELATIONS = {
    "HKY9aX6GAqACBBUT": ("R1", "Requirements Engineer", "Requirement Document", "é responsável por", "tem como responsável"),
    "H1.daX6GAqACBBSb": ("R2", "Requirement", "Requirements Stakeholder", "é obtido de", "é fonte de"),
    "HA9CSX6GAqACBBMS": ("R4", "Requirement Artifact", "Requirement", "descreve", "é descrito por"),
    "WgDdaX6GAqACBBTD": ("R5", "Requirements Stakeholder", "Requirement Artifact", "demonstra interesse em", "tem como interessado"),
    "m9btaX6GAqACBBQd": ("R6", "Requirement Artifact", "Requirement Document", "pertence a", "contém"),
}


def bounds(value):
    if value == "*":
        return 0, None
    low, sep, high = str(value).partition("..")
    if not low.isdecimal() or (sep and high != "*" and not high.isdecimal()):
        raise ValueError(f"Multiplicidade inválida: {value!r}")
    lower = int(low)
    upper = None if high == "*" else int(high if sep else low)
    if upper is not None and upper < lower:
        raise ValueError(f"Intervalo invertido: {value}")
    return lower, upper


def quantify(low, high):
    if high == low:
        return f"exatamente {low}"
    if high is None:
        return f"pelo menos {low}" if low else "zero ou mais"
    return f"entre {low} e {high}" if low else f"no máximo {high} (inclusive zero)"


def verbalize(meta, ends, derived):
    rule, left, right, forward, reverse = meta
    cards = {p["classe"]: bounds(p["cardinalidade"]) for p in ends}
    if len(ends) != 2 or set(cards) != {left, right}:
        raise ValueError(f"{rule}: revisar mapeamento das pontas {cards}")
    phrases = []
    for source, verb, target in [(left, forward, right), (right, reverse, left)]:
        phrases.append(f"Cada {source} {verb} {quantify(*cards[target])} {target}.")
    if derived:
        phrases.append("Relação derivada.")
    minimum = any(lo for lo, hi in cards.values())
    maximum = any(hi is not None for lo, hi in cards.values())
    kind = "cardinalidade_livre"
    if minimum and maximum:
        kind = "cardinalidade_minima_maxima"
    elif maximum:
        kind = "cardinalidade_maxima"
    elif minimum:
        kind = "cardinalidade_minima"
    if any(lo == hi for lo, hi in cards.values()):
        kind = "cardinalidade_exata"
    errors = ["omissao"] if minimum else []
    if minimum or maximum:
        errors.append("contradicao_cardinalidade")
    return " ".join(phrases), kind, errors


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
        raise ValueError(f"Mapeamento ausente: {STEREOTYPES_PATH}")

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
        f"[OK] IDs de classes encontrados: {valid}/{len(classes)} classes encontradas em ontology.json"
    )
    if missing:
        print(f"  [AVISO] Classes ausentes: {missing}")
    if mismatched_names:
        print(f"  [AVISO] Nomes divergentes: {mismatched_names}")
    if missing or mismatched_names:
        raise ValueError("Mapeamento de classes incompatível com o ReqON.")
    return classes


def main():
    with open(ONTOLOGY_PATH, encoding="utf-8") as f:
        data = json.load(f)

    elements = load_elements(data)
    id2name = {iid: meta["item"].get("name") for iid, meta in elements.items()}
    id2pkg = {iid: meta["pkg"] for iid, meta in elements.items()}

    # Validação ativa do mapeamento de estereótipos do artigo de referência
    stereotypes = validate_stereotypes(elements)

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
            raise ValueError(f"Relação obrigatória ausente: {rid}")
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
        sentence, kind, errors = verbalize(meta, ends, is_derived)
        regras.append({
            "id": meta[0],
            "tipo": kind,
            "relacao": rel_name,
            "relacao_id": rid,
            "is_derived": is_derived,
            "aggregation": aggregation,
            "regra_nl": sentence,
            "formal": format_relation_formal(rel_name, ends, is_derived=is_derived, aggregation=aggregation),
            "erro_alvo": errors,
            "pontas": ends,
            "fonte": id2pkg.get(rel.get("id"), "/ReqON"),
        })

    # --- R3 e demais GeneralizationSets disjuntos/completos ---
    parents = {
        (g["specific"]["id"], g["general"]["id"])
        for g in all_gens.values()
        if isinstance(g.get("specific"), dict) and isinstance(g.get("general"), dict)
    }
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
            expected = {"Simple Artifact", "Composite Artifact"}
            if not complete:
                raise ValueError("R3 perdeu a completude. Revise o recorte.")
        elif "nature" in gname.lower():
            rid = "R8"
            expected = {"Information Item", "Software Item", "Document"}
            if complete:
                raise ValueError("R8 mudou de cobertura. Revise o recorte.")
        else:
            continue
        if not disjoint or set(nomes_filhos) != expected or {f["generaliza"] for f in filhos} != {"Artifact"}:
            raise ValueError(f"{rid}: partição diferente da prevista.")
        subclasses = {f["especifica"]: f["especifica_id"] for f in filhos}
        inherited = [("Requirement Artifact", "Simple Artifact" if complete else "Information Item"),
                     ("Requirement Document", "Composite Artifact" if complete else "Document")]
        for child, parent in inherited:
            if (stereotypes[child]["id"], subclasses[parent]) not in parents:
                raise ValueError(f"{rid}: herança ausente de {child} para {parent}")
        coverage = "exatamente uma" if complete else "no máximo uma"
        regra_nl = (
            f"Cada Artifact pertence a {coverage} destas subclasses disjuntas: "
            + ", ".join(nomes_filhos) + ". "
            + " ".join(f"{child} é subtipo de {parent}." for child, parent in inherited)
        )
        erro_alvo = ["contradicao_disjuncao"]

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
                "como ancestral direto ou indireto no recorte avaliado."
            ),
            "formal": "∀ c: subkind(c) → ∃! k: kind_or_collective(k) ∧ k ∈ ancestors(c)",
            "erro_alvo": ["contradicao_estrutural"],
            "exemplo_violacao": (
                "Afirmar que 'Functional Requirement' (subkind) não tem nenhum provedor de identidade "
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
            "relacao": "Dependência relacional de um papel",
            "relacao_id": None,
            "regra_nl": (
                "Um tipo «role» é anti-rígido e depende de uma condição relacional. "
                "Negar toda condição relacional para o exercício de um papel é uma contradição. "
                "A especialização de Stakeholder por Requirements Engineer ou Requirements Stakeholder "
                "classifica o mesmo indivíduo e não exige outra pessoa. Não deduza um vínculo "
                "específico obrigatório apenas do estereótipo. Avalie omissões pelas multiplicidades."
            ),
            "formal": "∀ T,x: role(T) ∧ instancia(x,T) → ∃ r: fundamentaExercicio(r,x,T)",
            "erro_alvo": ["contradicao_estrutural"],
            "fonte": "Metamodelo OntoUML/UFO; estereótipos de Duarte et al. (2018)",
        },
        {
            "id": "R7e",
            "tipo": "estrutural_ufo",
            "relacao": "Invariante de partição: disjunção/rigidez entre especializações irmãs",
            "relacao_id": None,
            "regra_nl": "Uma instância não pode pertencer a duas subclasses do mesmo conjunto disjunto. A cobertura é independente da disjunção.",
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
    if sorted(r["id"] for r in regras) != "R1 R2 R3 R4 R5 R6 R7a R7b R7c R7d R7e R8".split():
        raise ValueError("Recorte incompleto ou duplicado.")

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
