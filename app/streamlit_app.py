import json
from pathlib import Path

import pandas as pd
import streamlit as st
import yaml

from frio.scenario import variation_mw

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REGIONS = {r["code"]: r["name"] for r in yaml.safe_load(
    (ROOT / "config" / "regions.yaml").read_text(encoding="utf-8"))["regions"]}

st.set_page_config(page_title="Thermosensibilité électrique", layout="wide")
st.title("Quand le froid frappe, quelles régions plient ?")
st.caption("Gradient = MW de consommation supplémentaires par °C en moins, sous 15 °C. "
           "Méthode simplifiée : une station par région, régression par heure locale.")

tab_grad, tab_sim, tab_qual = st.tabs(["Thermosensibilité", "Simulateur", "Qualité des données"])

with tab_grad:
    f = DATA / "export" / "thermosensibilite.parquet"
    if not f.exists():
        st.info("Lance `make all` pour produire les données.")
    else:
        df = pd.read_parquet(f)
        df["region"] = df["code_insee_region"].map(REGIONS)
        c1, c2 = st.columns(2)
        jour = c1.selectbox("Type de jour", ["ouvre", "weekend_ferie"])
        heures = c2.slider("Heures locales", 0, 23, (18, 20))
        d = df[(df.type_jour == jour) & df.heure_locale.between(*heures) & (df.n_obs >= 30)]
        # gradient négatif (conso monte quand T baisse) -> on l'affiche en positif : MW par °C en moins
        agg = (d.groupby(["region", "annee"], as_index=False)
                 .agg(mw_par_degre_en_moins=("gradient_mw_par_degre", lambda s: -s.mean())))
        last = agg[agg.annee == agg.annee.max()].sort_values("mw_par_degre_en_moins", ascending=False)
        c1.subheader(f"Par région ({int(agg.annee.max())})")
        c1.bar_chart(last.set_index("region")["mw_par_degre_en_moins"])
        c2.subheader("Évolution par année")
        c2.line_chart(agg.pivot(index="annee", columns="region", values="mw_par_degre_en_moins"))
        st.caption("Ordre de grandeur à comparer aux publications RTE (~2 400 MW/°C au niveau national).")

with tab_sim:
    if not f.exists():
        st.info("Lance `make all` pour produire les données.")
    else:
        st.subheader("Quelle demande supplémentaire pendant une heure de froid ?")
        valid = df[df.n_obs >= 30].dropna(subset=["gradient_mw_par_degre", "region"])
        if valid.empty:
            st.info("Aucune estimation avec au moins 30 observations.")
        else:
            left, right = st.columns(2)
            for col, field, label in [
                (left, "region", "Région"), (right, "annee", "Année de référence"),
                (left, "type_jour", "Jour de référence"), (right, "heure_locale", "Heure de Paris"),
            ]:
                options = sorted(valid[field].unique(), reverse=field == "annee")
                default = options.index(18) if field == "heure_locale" and 18 in options else 0
                valid = valid[valid[field] == col.selectbox(label, options, index=default)]
            row = valid.iloc[0]
            start = left.slider("Température initiale (°C)", -5, 20, 8)
            drop = right.slider("Baisse (°C)", 0, 10, 3)
            change = st.slider("Variation supposée de la sensibilité au froid (%)", -50, 50, 0, 5)
            delta = variation_mw(row.gradient_mw_par_degre, start, start - drop, change)
            st.metric(f"Variation estimée de {start} à {start - drop} °C", f"{delta:+,.1f} MW")
            st.caption(f"{row.n_obs} observations · R² = {row.r2:.2f} · "
                       f"Pente historique de {row.gradient_mw_par_degre:.1f} MW/°C")
            st.caption("Seule la baisse sous 15 °C intervient. Le curseur modifie la pente historique. "
                       "La part de chauffage électrique reste inconnue. Les températures extrêmes "
                       "peuvent dépasser la plage observée.")

with tab_qual:
    f = DATA / "quality" / "report.json"
    if not f.exists():
        st.info("Lance `make quality` pour générer le rapport.")
    else:
        rep = json.loads(f.read_text(encoding="utf-8"))
        st.caption(f"Généré le {rep['generated_at']}")
        for ds, rules in rep["datasets"].items():
            st.subheader(ds)
            st.dataframe(pd.DataFrame([{"statut": r["status"], "règle": r["rule"],
                                        "mesure": r["metric"], "seuil": r["threshold"]} for r in rules]),
                         hide_index=True, use_container_width=True)
