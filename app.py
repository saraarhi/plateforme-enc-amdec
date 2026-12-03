import pandas as pd
import requests
import streamlit as st

import os
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Plateforme e-NC (AMDEC)", layout="wide")

if "user" not in st.session_state:
    st.session_state.user = None

GRILLE_AMDEC = pd.DataFrame(
    [
        {
            "Note": 1,
            "Gravité (G) — Impact client / ligne": "Mineure : défaut esthétique léger, aucun arrêt de ligne",
            "Occurrence (O) — Fréquence": "Très rare : défaut exceptionnel (< 1 fois / mois)",
            "Détection (D) — Capacité de détection": "Certaine : contrôle automatique / détrompeur (Poka-Yoke)",
        },
        {
            "Note": 2,
            "Gravité (G) — Impact client / ligne": "Faible : retouche rapide en fin de ligne sans retard",
            "Occurrence (O) — Fréquence": "Peu fréquente : défaut isolé (1 à 2 fois / mois)",
            "Détection (D) — Capacité de détection": "Élevée : contrôle systématique en poste avec gabarit/test",
        },
        {
            "Note": 3,
            "Gravité (G) — Impact client / ligne": "Modérée : démontage partiel ou perte de cadence notable",
            "Occurrence (O) — Fréquence": "Occasionnelle : défaut régulier (1 fois / semaine)",
            "Détection (D) — Capacité de détection": "Moyenne : contrôle visuel opérateur selon gamme",
        },
        {
            "Note": 4,
            "Gravité (G) — Impact client / ligne": "Grave : blocage d'un poste ou risque de réclamation client",
            "Occurrence (O) — Fréquence": "Fréquente : défaut récurrent (plusieurs fois / semaine)",
            "Détection (D) — Capacité de détection": "Faible : contrôle par échantillonnage uniquement",
        },
        {
            "Note": 5,
            "Gravité (G) — Impact client / ligne": "Critique : arrêt complet de ligne, sécurité ou client prioritaire impacté",
            "Occurrence (O) — Fréquence": "Très fréquente : défaut quasi systématique (quotidien)",
            "Détection (D) — Capacité de détection": "Nulle / Très difficile : non détectable avant livraison client",
        },
    ]
)

BADGE = {
    "Rouge": "🔴",
    "Orange": "🟠",
    "Jaune": "🟡",
    "Vert": "🟢",
}


def afficher_tableau_reference():
    with st.expander("Tableau de cotation de référence AMDEC (Échelle 1 à 5)", expanded=True):
        st.dataframe(GRILLE_AMDEC, use_container_width=True, hide_index=True)
        st.caption(
            "Seuils IPR (G × O × D) : Rouge ≥ 80 (URGENT) | Orange 50–79 (ÉLEVÉ) | Jaune 25–49 (MOYEN) | Vert < 25 (FAIBLE)"
        )


def ecran_connexion():
    st.title("Connexion — Plateforme e-NC (Méthode AMDEC)")
    st.write("Connectez-vous avec votre identifiant et mot de passe pour accéder à votre espace.")

    with st.form("form_login", enter_to_submit=False):
        identifiant = st.text_input("Identifiant", placeholder="Ex: op1 ou qual1")
        mot_de_passe = st.text_input("Mot de passe", type="password", placeholder="••••")
        valider = st.form_submit_button("Se connecter")

    if valider:
        if not identifiant or not mot_de_passe:
            st.error("Veuillez saisir votre identifiant et votre mot de passe.")
        else:
            try:
                r = requests.post(
                    f"{API_URL}/login",
                    json={"identifiant": identifiant, "mot_de_passe": mot_de_passe},
                    timeout=10,
                )
                if r.status_code == 200:
                    st.session_state.user = r.json()
                    st.rerun()
                else:
                    st.error(r.json().get("detail", "Échec de la connexion"))
            except Exception as exc:
                st.error(f"Impossible de joindre le backend FastAPI ({API_URL}) : {exc}")

    with st.expander("Comptes de test disponibles (Base SQLite `utilisateurs`)"):
        try:
            users = requests.get(f"{API_URL}/utilisateurs", timeout=10).json()
            if users:
                st.dataframe(pd.DataFrame(users), use_container_width=True, hide_index=True)
                st.caption("Mot de passe des comptes de test : `1234`")
        except Exception:
            st.info("Démarrez le backend FastAPI pour voir la liste des utilisateurs.")


def vue_declaration(user: dict):
    st.header("Déclaration de Non-Conformité (Saisie Terrain)")
    afficher_tableau_reference()

    with st.form("form_nc_amdec", enter_to_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            perimetre = st.text_input("Périmètre / Zone *", placeholder="Ex: Ligne Assemblage 1")
            produit = st.text_input("Produit", value="Produit Y")
            serial_number = st.text_input("Numéro de série (SN) *", placeholder="Ex: SN-2026-001")
            reference_piece = st.text_input("Référence pièce *", placeholder="Ex: REF-CAP-09")
        with c2:
            st.subheader("Cotation AMDEC (1 à 5) — IPR = G × O × D")
            gravite = st.slider("Gravité (G)", min_value=1, max_value=5, value=3)
            occurrence = st.slider("Occurrence (O)", min_value=1, max_value=5, value=3)
            detection = st.slider("Détection (D)", min_value=1, max_value=5, value=3)
            st.caption(f"IPR estimé : **{gravite * occurrence * detection}** / 125")

        st.subheader("Description QQOQCCP")
        q1, q2, q3 = st.columns(3)
        with q1:
            qui = st.text_input("Qui", value=user["nom"])
            quoi = st.text_input("Quoi (défaut constaté)")
            ou = st.text_input("Où (poste)")
        with q2:
            quand = st.text_input("Quand")
            comment = st.text_input("Comment détecté")
            combien = st.number_input("Combien (quantité)", min_value=1, value=1)
        with q3:
            pourquoi = st.text_input("Pourquoi")
            photo = st.file_uploader("Photo du défaut", type=["png", "jpg", "jpeg"])

        submitted = st.form_submit_button("Déclarer la Non-Conformité (AMDEC)")

    if submitted:
        if not perimetre or not serial_number or not reference_piece:
            st.error("Veuillez renseigner le Périmètre, le SN et la Référence pièce.")
        else:
            payload = {
                "perimetre": perimetre,
                "produit": produit,
                "serial_number": serial_number,
                "reference_piece": reference_piece,
                "declare_par": f"{user['nom']} ({user['poste']})",
                "qui": qui,
                "quoi": quoi,
                "ou": ou,
                "quand": quand,
                "comment": comment,
                "combien": int(combien),
                "pourquoi": pourquoi,
                "gravite": int(gravite),
                "occurrence": int(occurrence),
                "detection": int(detection),
            }
            r = requests.post(f"{API_URL}/non-conformites", json=payload, timeout=10)
            if r.status_code == 200:
                created = r.json()
                if photo is not None:
                    requests.post(
                        f"{API_URL}/non-conformites/{created['id']}/photo",
                        files={"file": (photo.name, photo.getvalue(), photo.type)},
                        timeout=10,
                    )
                st.success(
                    f"NC #{created['id']} enregistrée — IPR = {created['ipr']} "
                    f"({BADGE.get(created['couleur'], '')} {created['niveau_priorite']})"
                )
            else:
                st.error(f"Erreur API : {r.text}")


def vue_declarations_qualite():
    st.header("Déclarations & Pilotage Qualité / Magasin")
    afficher_tableau_reference()

    try:
        items = requests.get(f"{API_URL}/non-conformites", timeout=10).json()
    except Exception as exc:
        st.error(f"Impossible de joindre le backend FastAPI ({API_URL}) : {exc}")
        st.stop()

    if not items:
        st.info("Aucune non-conformité enregistrée pour le moment.")
    else:
        for nc in items:
            emoji = BADGE.get(nc["couleur"], "⚪")
            titre = (
                f"{emoji} [{nc['niveau_priorite']} | IPR: {nc['ipr']}/125] "
                f"SN: {nc['serial_number']} — {nc['reference_piece']} ({nc['perimetre']}) | "
                f"Statut: {nc['statut']}"
            )
            with st.expander(titre, expanded=(nc["couleur"] == "Rouge" and not nc["sn_debloque_magasin"])):
                st.write(
                    f"**Déclarée par :** {nc.get('declare_par') or '-'} | "
                    f"**Cotation AMDEC :** $G={nc['gravite']}$, $O={nc['occurrence']}$, $D={nc['detection']}$ "
                    f"→ **IPR = {nc['ipr']}**"
                )
                st.write(
                    f"**QQOQCCP :** Qui={nc['qui']} | Quoi={nc['quoi']} | Où={nc['ou']} | "
                    f"Quand={nc['quand']} | Comment={nc['comment']} | Combien={nc['combien']} | Pourquoi={nc['pourquoi']}"
                )
                if nc.get("photo_nom"):
                    st.write(f"**Photo jointe :** `{nc['photo_nom']}`")
                if nc.get("action_corrective"):
                    st.write(
                        f"**Action Qualité :** `{nc['action_corrective']}` — "
                        f"Commentaire : {nc.get('commentaire_qualite') or '-'}"
                    )
                st.write(
                    f"**SN débloqué pour transfert magasin :** "
                    f"{'Oui (Clôturée)' if nc['sn_debloque_magasin'] else 'Non'}"
                )

                col_q, col_m = st.columns(2)
                with col_q:
                    action = st.selectbox(
                        "Action corrective Qualité",
                        ["Échange stock", "Retouche zone quarantaine", "Retour fournisseur"],
                        key=f"act_{nc['id']}",
                    )
                    comm = st.text_input("Commentaire Qualité", key=f"comm_{nc['id']}")
                    if st.button("Valider Décision Qualité", key=f"btn_q_{nc['id']}"):
                        res = requests.patch(
                            f"{API_URL}/non-conformites/{nc['id']}/decision",
                            json={"action_corrective": action, "commentaire_qualite": comm},
                            timeout=10,
                        )
                        if res.status_code == 200:
                            st.rerun()
                        else:
                            st.error(res.text)

                with col_m:
                    st.write("**Clôture & Magasinier**")
                    if st.button("Débloquer SN & Clôturer (Transfert Magasin)", key=f"btn_m_{nc['id']}"):
                        res = requests.patch(
                            f"{API_URL}/non-conformites/{nc['id']}/cloturer",
                            timeout=10,
                        )
                        if res.status_code == 200:
                            st.rerun()
                        else:
                            st.warning(res.json().get("detail", res.text))


if st.session_state.user is None:
    ecran_connexion()
else:
    user = st.session_state.user
    st.sidebar.markdown(f"**ID :** `{user['id']}` ({user['identifiant']})")
    st.sidebar.markdown(f"**Nom :** {user['nom']}")
    st.sidebar.markdown(f"**Poste :** `{user['poste']}`")
    if st.sidebar.button("Se déconnecter"):
        st.session_state.user = None
        st.rerun()

    st.title("Plateforme e-NC — Méthode AMDEC")
    if user["est_qualite"]:
        vue_declarations_qualite()
    else:
        vue_declaration(user)