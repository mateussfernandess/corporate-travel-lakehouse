"""Gerador de dados 100% sintéticos para a empresa fictícia VoyageFlow.

Determinístico (seed fixa) e sem dependências externas. As falhas injetadas de
propósito são contadas em ``manifest.json`` para os testes conferirem o QA.
"""
from __future__ import annotations

import argparse
import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

AS_OF = datetime(2026, 1, 31, 12, 0, tzinfo=UTC)
HISTORY_DAYS = 365

COMPANY_NAMES = [
    "Acme Tech", "Helios Logistics", "Verdant Bio", "Quasar Foods", "Nimbus Energy",
    "Orchid Retail", "Basalt Mining", "Lumen Health", "Cobalt Studios", "Juniper Agro",
    "Meridian Labs", "Pelican Freight", "Saffron Media", "Tundra Systems", "Zephyr Works",
]
FIRST_NAMES = ["Alex", "Bruna", "Caio", "Dani", "Elis", "Fabio", "Gabi", "Hugo", "Iris",
               "Jordan", "Kim", "Lara", "Mauro", "Nina", "Otto", "Pri", "Rafa", "Sam",
               "Tito", "Vera"]
LAST_NAMES = ["Exemplo", "Ficticio", "Amostra", "Sintetico", "Modelo", "Teste", "Demo"]
COST_CENTERS = ["CC-SALES", "CC-OPS", "CC-TECH", "CC-FIN", "CC-HR"]
SERVICES = {"AIR": (350, 2400), "HOTEL": (180, 1500), "CAR": (90, 700), "FEE": (15, 80)}

# Motivos em texto livre, como chegariam de um sistema de origem pouco estruturado.
POLICY_REASONS = {
    "advance_booking": [
        "Compra fora da antecedência mínima", "ANTECEDENCIA INFERIOR A 7 DIAS",
        "late booking - less than 7 days", "Emitido sem antecedência",
    ],
    "rate_cap_exceeded": [
        "Diária acima do teto da política", "valor acima do limite",
        "Rate above policy cap", "TARIFA ACIMA DO TETO",
    ],
    "non_preferred_supplier": [
        "Fornecedor não preferencial", "hotel fora da rede preferencial",
        "non-preferred vendor selected",
    ],
    "cabin_class": ["Classe executiva sem alçada", "Business class not allowed",
                    "cabine superior à permitida"],
    "unclassified": ["autorizado pelo gestor", "ver observação", "conforme combinado"],
}
NPS_COMMENTS = ["Processo simples", "Demora no atendimento", "Boa opção de hotel",
                "Voo remarcado sem aviso", "Tudo certo", ""]
STAMP = "%Y-%m-%dT%H:%M:%SZ"


def iso(moment: datetime) -> str:
    return moment.strftime(STAMP)


def next_batch(moment: datetime) -> datetime:
    """Carga diária às 06:00 UTC seguinte ao evento."""
    batch = moment.replace(hour=6, minute=0, second=0, microsecond=0)
    return batch if batch > moment else batch + timedelta(days=1)


def generate(bookings: int = 4000, seed: int = 42, scenario: str = "healthy",
             duplicate_rate: float = 0.01, invalid_rate: float = 0.005,
             stale_days: int = 3) -> dict:
    """Retorna as entidades sintéticas e o manifesto das falhas injetadas."""
    if scenario not in {"healthy", "stale"}:
        raise ValueError(f"cenário desconhecido: {scenario}")
    rng = random.Random(seed)

    companies = [
        {"company_id": f"CMP-{i:03d}", "company_name": name,
         "domain": f"{name.split()[0].lower()}.example.com"}
        for i, name in enumerate(COMPANY_NAMES, 1)
    ]
    travelers = []
    for i in range(1, 301):
        company = rng.choice(companies)
        first, last = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
        travelers.append({
            "traveler_id": f"TRV-{i:04d}", "company_id": company["company_id"],
            "full_name": f"{first} {last} {i:04d}",
            "email": f"traveler{i:04d}@{company['domain']}",
            "cost_center": rng.choice(COST_CENTERS),
        })

    items: list[dict] = []
    nps: list[dict] = []
    first_instant = AS_OF - timedelta(days=HISTORY_DAYS)
    last_instant = AS_OF.replace(hour=5)
    span = int((last_instant - first_instant).total_seconds())
    # As últimas reservas caem nas 20 h anteriores à última carga (dado recente garantido).
    instants = [first_instant + timedelta(seconds=rng.randrange(span))
                for _ in range(bookings - 5)]
    instants += [last_instant - timedelta(hours=rng.randrange(1, 20)) for _ in range(5)]

    for number, requested in enumerate(sorted(instants), 1):
        booking_id = f"BKG-{number:06d}"
        traveler = rng.choice(travelers)
        travel_date = (requested + timedelta(days=rng.randrange(1, 45))).date()
        main = rng.choices(["AIR", "HOTEL", "CAR"], weights=[55, 35, 10])[0]
        services = [main]
        if main == "AIR" and rng.random() < 0.55:
            services.append("HOTEL")
        if rng.random() < 0.35:
            services.append("FEE")
        status = rng.choices(["CONFIRMED", "CANCELLED", "REFUNDED"], weights=[90, 7, 3])[0]
        for position, service in enumerate(services, 1):
            low, high = SERVICES[service]
            lowest = round(rng.uniform(low, high), 2)
            paid = lowest if rng.random() < 0.6 else round(lowest * rng.uniform(1.01, 1.4), 2)
            reference = round(paid * rng.uniform(1.0, 1.3), 2)
            out = service != "FEE" and rng.random() < 0.16
            category = (rng.choices(list(POLICY_REASONS), weights=[40, 25, 18, 12, 5])[0]
                        if out else None)
            items.append({
                "booking_item_id": f"{booking_id}-{position}", "booking_id": booking_id,
                "company_id": traveler["company_id"], "traveler_id": traveler["traveler_id"],
                "service_type": service, "status": status,
                "requested_at": iso(requested), "travel_date": travel_date.isoformat(),
                "paid_amount": f"{paid:.2f}", "lowest_fare_amount": f"{lowest:.2f}",
                "reference_fare_amount": f"{reference:.2f}",
                "is_out_of_policy": "true" if out else "false",
                "policy_violation_reason": rng.choice(POLICY_REASONS[category]) if out else None,
                "source_updated_at": iso(requested), "ingested_at": iso(next_batch(requested)),
            })
        if status == "CONFIRMED" and rng.random() < 0.3:
            answered = requested + timedelta(days=rng.randrange(1, 20))
            if next_batch(answered) <= AS_OF:
                nps.append({
                    "response_id": f"NPS-{number:06d}", "booking_id": booking_id,
                    "score": str(rng.choices(
                        range(11), weights=[1, 1, 1, 2, 2, 4, 5, 10, 18, 26, 30])[0]),
                    "channel": rng.choice(["email", "app", "chat"]),
                    "comment": rng.choice(NPS_COMMENTS),
                    "responded_at": iso(answered), "ingested_at": iso(next_batch(answered)),
                })

    if scenario == "stale":
        # Simula "HTTP 200 sem dados": as cargas dos últimos dias vieram vazias.
        cutoff = iso(AS_OF - timedelta(days=stale_days))
        items = [row for row in items if row["ingested_at"] <= cutoff]
        nps = [row for row in nps if row["ingested_at"] <= cutoff]

    # Falha 1: valores negativos e datas invertidas, em linhas distintas.
    invalid_count = max(2, round(len(items) * invalid_rate))
    invalid_rows = rng.sample(items, invalid_count)
    for index, row in enumerate(invalid_rows):
        if index < invalid_count // 2:
            row["paid_amount"] = f"-{row['paid_amount']}"
        else:
            requested = datetime.strptime(row["requested_at"], STAMP)
            row["travel_date"] = (requested - timedelta(days=3)).date().isoformat()

    # Falha 2: reenvio do mesmo item em carga posterior (duplicata na Bronze).
    duplicate_count = max(1, round(len(items) * duplicate_rate))
    latest = max(row["ingested_at"] for row in items)
    duplicates = []
    for row in rng.sample(items, duplicate_count):
        resent = datetime.strptime(row["ingested_at"], STAMP) + timedelta(days=1)
        duplicates.append({**row, "ingested_at": min(iso(resent.replace(hour=6)), latest)})
    items += duplicates

    invalid_ids = {row["booking_item_id"] for row in invalid_rows}
    unclassified = {
        row["booking_item_id"] for row in items
        if row["policy_violation_reason"] in POLICY_REASONS["unclassified"]
    } - invalid_ids

    manifest = {
        "seed": seed, "scenario": scenario, "as_of": iso(AS_OF), "synthetic": True,
        "bronze_item_rows": len(items), "distinct_items": len(items) - duplicate_count,
        "injected_duplicates": duplicate_count, "injected_invalid_items": invalid_count,
        "injected_unclassified_reasons": len(unclassified), "nps_rows": len(nps),
    }
    return {"companies": companies, "travelers": travelers, "booking_items": items,
            "nps_responses": nps, "manifest": manifest}


def write(dataset: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in dataset.items():
        if name == "manifest":
            (out_dir / "manifest.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
            continue
        with (out_dir / f"{name}.ndjson").open("w", encoding="utf-8", newline="\n") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/raw")
    parser.add_argument("--bookings", type=int, default=4000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scenario", choices=["healthy", "stale"], default="healthy")
    args = parser.parse_args(argv)
    dataset = generate(args.bookings, args.seed, args.scenario)
    write(dataset, Path(args.out))
    print(json.dumps(dataset["manifest"], indent=2))


if __name__ == "__main__":
    main()
