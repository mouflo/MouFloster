"""Registre des posters envoyés dans la médiathèque : quel fichier MouFloster (dans le dossier de sortie) a été posé à quel endroit.

Sert aux sagas et aux séries : l'alignement prend TON poster comme modèle, même si un autre programme (Radarr, Emby…) a remis
un autre poster par-dessus dans la médiathèque, et l'interface le signale. Fichier : data/envois.json (jamais sur GitHub).
Au premier passage, les envois déjà faits sont relus dans le journal de l'appli (lignes « ✅ Sauvegardé » puis « 📁 Médiathèque »).
"""
import json
import os
import re
import threading
from pathlib import Path

FICHIER = Path(__file__).parent / "data" / "envois.json"
_verrou = threading.Lock()
_memo = {"data": None}

_LIGNE_SAUVE = re.compile(r"✅ Sauvegardé: (.+\.jpg)\s*$")
_LIGNE_ENVOI = re.compile(r"📁 Médiathèque: (.+?) \(action=(replace|copy)")


def _historique():
    """Envois relus dans le journal : chaque « 📁 Médiathèque » reprend le dernier « ✅ Sauvegardé » qui le précède."""
    envois = {}
    for f in sorted(FICHIER.parent.glob("moufloster.log*"), reverse=True):      # .log.2, .log.1 puis .log : du plus ancien au plus récent
        try:
            lignes = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        dernier = None
        for ligne in lignes:
            m = _LIGNE_SAUVE.search(ligne)
            if m:
                dernier = os.path.basename(m.group(1))
                continue
            m = _LIGNE_ENVOI.search(ligne)
            if m and dernier:
                envois[m.group(1)] = dernier
    return envois


def _lire():
    if _memo["data"] is not None:
        return _memo["data"]
    data = None
    try:
        with open(FICHIER, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = None
    if not isinstance(data, dict):
        data = _historique()
        _ecrire(data)
    _memo["data"] = data
    return data


def _ecrire(data):
    try:
        FICHIER.parent.mkdir(parents=True, exist_ok=True)
        tmp = FICHIER.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, FICHIER)
    except OSError:
        pass


def noter(ecrit, fichier_sauve):
    """ecrit : « Films HD/Titre (2010)/poster.jpg » (comme dans le journal) ; fichier_sauve : nom du poster dans le dossier de sortie."""
    if not ecrit or not fichier_sauve:
        return
    with _verrou:
        data = dict(_lire())
        data[ecrit] = os.path.basename(fichier_sauve)
        _ecrire(data)
        _memo["data"] = data


def fichier_envoye(rel, nom, dossier_sortie):
    """Chemin de TON poster envoyé à cet endroit (dans le dossier de sortie), ou None s'il n'y en a pas (ou plus)."""
    with _verrou:
        sauve = _lire().get(f"{rel}/{nom}")
    if not sauve or not dossier_sortie:
        return None
    chemin = Path(dossier_sortie) / sauve
    return chemin if chemin.is_file() else None
