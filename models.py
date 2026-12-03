from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from database import Base


class UtilisateurDB(Base):
    __tablename__ = "utilisateurs"

    id = Column(Integer, primary_key=True, index=True)
    identifiant = Column(String(80), unique=True, nullable=False, index=True)
    nom = Column(String(120), nullable=False)
    poste = Column(String(80), nullable=False)  # Ex: "OPÉRATRICE", "CHEF_DE_LIGNE", "QUALITÉ", "MAGASINIER"
    mot_de_passe = Column(String(120), nullable=False)


class NonConformiteDB(Base):
    __tablename__ = "non_conformites_amdec"

    id = Column(Integer, primary_key=True, index=True)

    # Saisie terrain
    perimetre = Column(String(120), nullable=False)
    produit = Column(String(120), default="Produit Y")
    serial_number = Column(String(120), nullable=False, index=True)
    reference_piece = Column(String(120), nullable=False)
    declare_par = Column(String(120), nullable=True)

    # QQOQCCP
    qui = Column(String(120), default="")
    quoi = Column(Text, default="")
    ou = Column(String(120), default="")
    quand = Column(String(120), default="")
    comment = Column(Text, default="")
    combien = Column(Integer, default=1)
    pourquoi = Column(Text, default="")

    # Photo
    photo_nom = Column(String(255), nullable=True)

    # Critères AMDEC (G, O, D de 1 à 5) et IPR
    gravite = Column(Integer, nullable=False)
    occurrence = Column(Integer, nullable=False)
    detection = Column(Integer, nullable=False)
    ipr = Column(Integer, nullable=False)

    niveau_priorite = Column(String(30), nullable=False)
    couleur = Column(String(20), nullable=False)

    # Workflow & Clôture
    statut = Column(String(40), default="EN_ATTENTE_TRAITEMENT")
    action_corrective = Column(String(80), nullable=True)
    commentaire_qualite = Column(Text, nullable=True)
    sn_debloque_magasin = Column(Boolean, default=False)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))