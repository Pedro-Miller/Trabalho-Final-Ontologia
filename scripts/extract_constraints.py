#!/usr/bin/env python3
"""Extrai restrições do ReqON (OntoUML/UFO Catalog) para data/restricoes.json
e gera o catálogo completo das relações canônicas em data/restricoes_full.json."""

import json
from pathlib import Path

ONTOLOGY_PATH = Path("data/ontologia/duarte2018reqon/ontology.json")
OUTPUT_PATH = Path("data/restricoes.json")
FULL_OUTPUT_PATH = Path("data/restricoes_full.json")

CANONICAL_IDS = {
    "Requirement": "FoZ8SX6GAqACBBKj",
    "Functional Requirement": "ACl8SX6GAqACBBKv",
    "Non-functional Requirement": "EAM1aX6GAqACBBIl",
    "Requirement Artifact": "c9Y8SX6GAqACBBIl",
    "Requirement Document": "RMTtaX6GAqACBBQU",
    "Requirements Engineer": "lf8daX6GAqACBBRs",
    "Requirements Stakeholder": "4f0daX6GAqACBBRg",
    "Stakeholder": "1lAuaX6GAqACBAuc",
    "Program Specification": "hKa8SX6GAqACBBJh",
    "Program": "G9M8SX6GAqACBBI3",
    "Software Function Universal": "vct8SX6GAqACBBK9",
}

KEY_RELATIONS = {
    "HKY9aX6GAqACBBUT": {
        "id_regra": "R1",
        "tipo": "cardinalidade_minima",
        "regra_nl": "Todo Requirement Document deve ter pelo menos 1 Requirements Engineer responsável.",
        "formal": "responsible for: Requirement Document [0..*] -- Requirements Engineer [1..*] -> para cada Requirement Document, |Requirements Engineer| >= 1",
        "erro_alvo": ["omissao"],
    },
    "H1.daX6GAqACBBSb": {
        "id_regra": "R2",
        "tipo": "cardinalidade_minima",
        "regra_nl": "Todo Requirement deve ser obtido de pelo menos 1 Requirements Stakeholder.",
        "formal": "got from: Requirement [0..*] -- Requirements Stakeholder [1..*] -> para cada Requirement, |Requirements Stakeholder| >= 1",
        "erro_alvo": ["omissao"],
    },
    "HA9CSX6GAqACBBMS": {
        "id_regra": "R4",
        "tipo": "cardinalidade_exata",
        "regra_nl": "Todo Requirement Artifact deve descrever exatamente 1 Requirement (nem 0, nem 2 ou mais).",
        "formal": "describes: Requirement Artifact [0..*] -- Requirement [1] -> para cada Requirement Artifact, |Requirement| == 1",
        "erro_alvo": ["omissao", "contradicao_cardinalidade"],
    },
    "WgDdaX6GAqACBBTD": {
        "id_regra": "R5",
        "tipo": "cardinalidade_minima",
        "regra_nl": "Todo Requirement Artifact deve ter pelo menos 1 Requirements Stakeholder interessado.",
        "formal": "interested in: Requirements Stakeholder [1..*] -- Requirement Artifact [1..*] -> para cada Requirement Artifact, |Requirements Stakeholder| >= 1",
        "erro_alvo": ["omissao"],
    },
    "m9btaX6GAqACBBQd": {
        "id_regra": "R6",
        "tipo": "cardinalidade_minima_maxima",
        "regra_nl": "Todo Requirement Document contém pelo menos 1 Requirement Artifact; e um Requirement Artifact pertence a no máximo 1 Requirement Document.",
        "formal": "Requirement Artifact [1..*] -- Requirement Document [0..1]",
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
        full_path = f"{path}/{pname}"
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
    return pkg in ("/ReqON", "/ReqON/UFO-C", "/ReqON/UFO-A", "/ReqON/UFO-B")


def main():
    with open(ONTOLOGY_PATH, encoding="utf-8") as f:
        data = json.load(f)

    elements = load_elements(data)
    id2name = {iid: meta["item"].get("name") for iid, meta in elements.items()}
    id2pkg = {iid: meta["pkg"] for iid, meta in elements.items()}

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

    # --- R1, R2, R4, R5, R6 ---
    for rid, meta in KEY_RELATIONS.items():
        rel = rels_by_id.get(rid)
        if not rel:
            print(f"[AVISO] Relação {rid} ({meta['id_regra']}) não encontrada.")
            continue
        ends = []
        for p in rel.get("properties") or []:
            pt = p.get("propertyType") or {}
            tid = pt.get("id") if isinstance(pt, dict) else None
            ends.append({
                "papel": p.get("name") or "",
                "cardinalidade": p.get("cardinality"),
                "classe_id": tid,
                "classe": id2name.get(tid, tid),
                "pacote": id2pkg.get(tid, ""),
            })
        rel_name = rel.get("name") or f"(sem nome) {rid}"
        regras.append({
            "id": meta["id_regra"],
            "tipo": meta["tipo"],
            "relacao": rel_name,
            "relacao_id": rid,
            "regra_nl": meta["regra_nl"],
            "formal": meta["formal"],
            "erro_alvo": meta["erro_alvo"],
            "pontas": ends,
            "fonte": "/ReqON",
        })

    # --- R3 e demais GeneralizationSets disjuntos/completos ---
    idx_extra = 0
    for gs in gsets:
        gname = gs.get("name") or "(sem nome)"
        filhos = []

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

            if is_canonical_pkg(id2pkg.get(spec, "")) or is_canonical_pkg(id2pkg.get(gen, "")):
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
            regra_nl = (
                f"GeneralizationSet {gname} ({conj}) sobre {', '.join(nomes_filhos)}: "
                + ("uma instância não pode pertencer a mais de uma subclasse." if disjoint
                   else "toda instância do supertipo deve pertencer a uma das subclasses.")
            )
            erro_alvo = ["contradicao_disjuncao"] if disjoint else ["omissao_completude"]

        regras.append({
            "id": rid,
            "tipo": "disjuncao_completude",
            "relacao": gname,
            "relacao_id": gs.get("id"),
            "regra_nl": regra_nl,
            "formal": f"disjoint={disjoint}; complete={complete}; filhos={nomes_filhos}",
            "erro_alvo": erro_alvo,
            "filhos": filhos,
            "isDisjoint": disjoint,
            "isComplete": complete,
            "fonte": "GeneralizationSet",
        })

    # --- R7 estrutural UFO ---
    regras.append({
        "id": "R7",
        "tipo": "estrutural_ufo",
        "relacao": "Metamodelo OntoUML/UFO",
        "relacao_id": None,
        "regra_nl": (
            "Regras estruturais UFO: um subkind não pode ser pai de um kind; "
            "especializações devem preservar rigidez, identidade e estereótipos compatíveis "
            "(ex.: Requirements Engineer é role/subkind de Stakeholder)."
        ),
        "formal": "subkind !< kind; identidade herdada do kind; rigidez preservada",
        "erro_alvo": ["contradicao_estrutural"],
        "fonte": "Metamodelo OntoUML/UFO",
    })

    # Ordena R1..Rn
    def sort_key(r):
        num = r["id"][1:]
        return int(num) if num.isdigit() else 999

    regras.sort(key=sort_key)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(regras, f, ensure_ascii=False, indent=2)

    # --- Catálogo completo das relações do pacote canônico ---
    full = []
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
                "classe_id": tid,
                "classe": id2name.get(tid, tid),
                "pacote": id2pkg.get(tid, ""),
            })
        if ends:
            full.append({
                "relacao": rel.get("name") or f"(sem nome) {rid}",
                "relacao_id": rid,
                "pontas": ends,
            })

    with open(FULL_OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(full, f, ensure_ascii=False, indent=2)

    print(f"[OK] {len(regras)} restrições curadas -> {OUTPUT_PATH}")
    for r in regras:
        print(f"  - {r['id']}: [{r['tipo']}] {r['relacao']}")
    print(f"[OK] {len(full)} relações do pacote canônico -> {FULL_OUTPUT_PATH}")


if __name__ == "__main__":
    main()