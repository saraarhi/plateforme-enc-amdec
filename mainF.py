from datetime import datetime
from enum import Enum
from pathlib import Path
import shutil
from typing import Optional

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import NonConformiteDB, UtilisateurDB

Base.metadata.create_all(bind=engine)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(title="e-NC Backend API - Méthode AMDEC")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def initialiser_utilisateurs(db: Session):
    if db.query(UtilisateurDB).count() > 0:
        return
    comptes = [
        UtilisateurDB(identifiant="op1", nom="Salma Benali", poste="OPÉRATRICE", mot_de_passe="1234"),
        UtilisateurDB(identifiant="op2", nom="Khadija Mansouri", poste="OPÉRATRICE", mot_de_passe="1234"),
        UtilisateurDB(identifiant="chef1", nom="Youssef El Idrissi", poste="CHEF_DE_LIGNE", mot_de_passe="1234"),
        UtilisateurDB(identifiant="qual1", nom="Nadia Tazi", poste="QUALITÉ", mot_de_passe="1234"),
        UtilisateurDB(identifiant="mag1", nom="Omar Chakir", poste="MAGASINIER", mot_de_passe="1234"),
    ]
    db.add_all(comptes)
    db.commit()


with next(get_db()) as _db:
    initialiser_utilisateurs(_db)


class LoginInput(BaseModel):
    identifiant: str
    mot_de_passe: str


class UtilisateurCreate(BaseModel):
    identifiant: str
    nom: str
    poste: str
    mot_de_passe: str


class UtilisateurResponse(BaseModel):
    id: int
    identifiant: str
    nom: str
    poste: str
    est_qualite: bool

    class Config:
        from_attributes = True


class ActionCorrective(str, Enum):
    ECHANGE_STOCK = "Échange stock"
    RETOUCHE_QUARANTAINE = "Retouche zone quarantaine"
    RETOUR_FOURNISSEUR = "Retour fournisseur"


class NCCreate(BaseModel):
    perimetre: str
    produit: str = "Produit Y"
    serial_number: str
    reference_piece: str
    declare_par: Optional[str] = None

    qui: str = ""
    quoi: str = ""
    ou: str = ""
    quand: str = ""
    comment: str = ""
    combien: int = 1
    pourquoi: str = ""

    gravite: int = Field(default=3, ge=1, le=5)
    occurrence: int = Field(default=3, ge=1, le=5)
    detection: int = Field(default=3, ge=1, le=5)


class DecisionInput(BaseModel):
    action_corrective: ActionCorrective
    commentaire_qualite: str = ""


class NCResponse(BaseModel):
    id: int
    perimetre: str
    produit: str
    serial_number: str
    reference_piece: str
    declare_par: Optional[str]
    qui: str
    quoi: str
    ou: str
    quand: str
    comment: str
    combien: int
    pourquoi: str
    photo_nom: Optional[str]
    gravite: int
    occurrence: int
    detection: int
    ipr: int
    niveau_priorite: str
    couleur: str
    statut: str
    action_corrective: Optional[str]
    commentaire_qualite: Optional[str]
    sn_debloque_magasin: bool
    created_at: datetime

    class Config:
        from_attributes = True


def est_poste_qualite(poste: str) -> bool:
    normalise = (
        poste.strip()
        .upper()
        .replace("É", "E")
        .replace("È", "E")
        .replace("Ê", "E")
    )
    return normalise in {"QUALITE", "QUALITÉ", "QUALITY", "RESPONSABLE QUALITE", "INGENIEUR QUALITE"}


def calculer_ipr_amdec(gravite: int, occurrence: int, detection: int):
    ipr = gravite * occurrence * detection
    if ipr >= 80:
        niveau, couleur = "URGENT", "Rouge"
    elif ipr >= 50:
        niveau, couleur = "ÉLEVÉ", "Orange"
    elif ipr >= 25:
        niveau, couleur = "MOYEN", "Jaune"
    else:
        niveau, couleur = "FAIBLE", "Vert"
    return ipr, niveau, couleur


@app.get("/")
def root():
    return {"status": "ok", "methode": "AMDEC", "service": "e-NC FastAPI + SQLite"}


@app.post("/login", response_model=UtilisateurResponse)
def login(data: LoginInput, db: Session = Depends(get_db)):
    user = (
        db.query(UtilisateurDB)
        .filter(
            UtilisateurDB.identifiant == data.identifiant.strip(),
            UtilisateurDB.mot_de_passe == data.mot_de_passe,
        )
        .first()
    )
    if not user:
        raise HTTPException(status_code=401, detail="Identifiant ou mot de passe incorrect")

    return UtilisateurResponse(
        id=user.id,
        identifiant=user.identifiant,
        nom=user.nom,
        poste=user.poste,
        est_qualite=est_poste_qualite(user.poste),
    )


@app.get("/utilisateurs", response_model=list[UtilisateurResponse])
def lister_utilisateurs(db: Session = Depends(get_db)):
    users = db.query(UtilisateurDB).order_by(UtilisateurDB.id.asc()).all()
    return [
        UtilisateurResponse(
            id=u.id,
            identifiant=u.identifiant,
            nom=u.nom,
            poste=u.poste,
            est_qualite=est_poste_qualite(u.poste),
        )
        for u in users
    ]


@app.post("/utilisateurs", response_model=UtilisateurResponse)
def creer_utilisateur(data: UtilisateurCreate, db: Session = Depends(get_db)):
    existant = db.query(UtilisateurDB).filter(UtilisateurDB.identifiant == data.identifiant.strip()).first()
    if existant:
        raise HTTPException(status_code=400, detail="Cet identifiant existe déjà")

    user = UtilisateurDB(
        identifiant=data.identifiant.strip(),
        nom=data.nom.strip(),
        poste=data.poste.strip().upper(),
        mot_de_passe=data.mot_de_passe,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UtilisateurResponse(
        id=user.id,
        identifiant=user.identifiant,
        nom=user.nom,
        poste=user.poste,
        est_qualite=est_poste_qualite(user.poste),
    )


@app.post("/non-conformites", response_model=NCResponse)
def creer_nc(data: NCCreate, db: Session = Depends(get_db)):
    ipr, niveau, couleur = calculer_ipr_amdec(data.gravite, data.occurrence, data.detection)

    nc = NonConformiteDB(
        perimetre=data.perimetre,
        produit=data.produit,
        serial_number=data.serial_number,
        reference_piece=data.reference_piece,
        declare_par=data.declare_par,
        qui=data.qui,
        quoi=data.quoi,
        ou=data.ou,
        quand=data.quand,
        comment=data.comment,
        combien=data.combien,
        pourquoi=data.pourquoi,
        gravite=data.gravite,
        occurrence=data.occurrence,
        detection=data.detection,
        ipr=ipr,
        niveau_priorite=niveau,
        couleur=couleur,
        statut="EN_ATTENTE_TRAITEMENT",
    )
    db.add(nc)
    db.commit()
    db.refresh(nc)
    return nc


@app.post("/non-conformites/{nc_id}/photo", response_model=NCResponse)
def upload_photo(nc_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    nc = db.query(NonConformiteDB).filter(NonConformiteDB.id == nc_id).first()
    if not nc:
        raise HTTPException(status_code=404, detail="NC introuvable")

    safe_name = f"nc_{nc_id}_{Path(file.filename).name}"
    dest = UPLOAD_DIR / safe_name
    with dest.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    nc.photo_nom = safe_name
    db.commit()
    db.refresh(nc)
    return nc


@app.get("/non-conformites", response_model=list[NCResponse])
def lister_nc(db: Session = Depends(get_db)):
    return (
        db.query(NonConformiteDB)
        .order_by(NonConformiteDB.ipr.desc(), NonConformiteDB.created_at.desc())
        .all()
    )


@app.patch("/non-conformites/{nc_id}/decision", response_model=NCResponse)
def decision_qualite(nc_id: int, dec: DecisionInput, db: Session = Depends(get_db)):
    nc = db.query(NonConformiteDB).filter(NonConformiteDB.id == nc_id).first()
    if not nc:
        raise HTTPException(status_code=404, detail="NC introuvable")

    nc.action_corrective = dec.action_corrective.value
    nc.commentaire_qualite = dec.commentaire_qualite
    nc.statut = "DECISION_VALIDEE"
    db.commit()
    db.refresh(nc)
    return nc


@app.patch("/non-conformites/{nc_id}/cloturer", response_model=NCResponse)
def cloturer_magasin(nc_id: int, db: Session = Depends(get_db)):
    nc = db.query(NonConformiteDB).filter(NonConformiteDB.id == nc_id).first()
    if not nc:
        raise HTTPException(status_code=404, detail="NC introuvable")
    if not nc.action_corrective:
        raise HTTPException(
            status_code=400,
            detail="Action corrective Qualité requise avant déblocage et transfert magasin",
        )

    nc.sn_debloque_magasin = True
    nc.statut = "CLOTUREE_TRANSFERT_MAGASIN"
    db.commit()
    db.refresh(nc)
    return nc