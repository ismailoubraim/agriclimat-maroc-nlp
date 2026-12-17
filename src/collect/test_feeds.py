"""
Teste tous les flux déclarés dans config/sources.yaml (actifs ET inactifs).

Usage :
    python -m src.collect.test_feeds

Pour chaque flux, affiche : OK/KO, nombre d'articles, date du plus récent.
Utile avant d'ajouter un flux, ou pour vérifier qu'un site n'a pas changé son
adresse de flux. N'écrit rien dans MongoDB.
"""

from src.collect.fetch import Telechargeur
from src.collect.rss import lire_flux, url_google_news
from src.config import charger_sources


def main() -> None:
    config = charger_sources()
    p = config["parametres"]
    tel = Telechargeur(p["user_agent"], p["delai_secondes"], p["timeout"])

    # On teste tout, y compris les flux désactivés.
    a_tester = [(f["nom"], f["url"], f.get("actif", True)) for f in config.get("flux_rss", [])]
    gn = config.get("google_news", {})
    for mot in gn.get("mots_cles", []):
        a_tester.append((f"GoogleNews:{mot}", url_google_news(gn["url_modele"], mot), gn.get("actif", False)))

    print(f"{'':4}{'Source':42}{'Actif':7}{'Nb':>5}  Plus récent")
    for nom, url, actif in a_tester:
        try:
            entrees = lire_flux(tel, url, nom)
            dates = [e.date_publication for e in entrees if e.date_publication]
            recent = max(dates).strftime("%Y-%m-%d %H:%M") if dates else "?"
            print(f"OK  {nom:42}{str(actif):7}{len(entrees):>5}  {recent}")
        except Exception as e:
            print(f"KO  {nom:42}{str(actif):7}{'-':>5}  {str(e)[:70]}")


if __name__ == "__main__":
    main()
