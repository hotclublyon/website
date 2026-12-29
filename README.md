# Site du Hot Club de Lyon

Site statique construit avec [Hugo](https://gohugo.io/), publié sur GitHub Pages. Dix langues (français, anglais, espagnol, portugais du Brésil, italien, allemand, néerlandais, chinois simplifié, japonais, coréen), aucun cookie, aucune ressource chargée depuis un autre site.

## Ajouter un concert

**Sans toucher au code** : connectez-vous sur [app.pagescms.org](https://app.pagescms.org) avec un compte GitHub ayant accès au dépôt, puis « Concerts » → nouvelle entrée. Le formulaire est décrit dans `.pages.yml`.

**Avec un fichier** : créez `content/agenda/2027/2027-04-01-nom-du-groupe.md` (ou `hugo new content agenda/2027/2027-04-01-nom-du-groupe.md`) :

```yaml
---
title: "Nom du groupe"
date: 2027-04-01
heure: "20h30"
genre: "Jazz Moderne"
tags: [jazz-actuel]
gamme: "Régulier"
tarif: "13 € / 16 € / 20 €"
billetterie: "https://billetterie.hotclubjazzlyon.com/la_billetterie/evenement/…"
image: "/media/concerts/2027/photo.jpg"
musiciens:
  - "Prénom Nom : piano"
video: "https://www.youtube.com/watch?v=…"
---

Présentation du concert.
```

- La photo se place dans `assets/media/concerts/2027/`. Le site la redimensionne et la compresse.
- Seuls `title` et `date` sont obligatoires. Sans `billetterie`, le bouton mène à l'accueil de la billetterie.
- **Concert complet** : ajoutez `complet` dans `tags`.
- Filtres disponibles : `jam`, `jazz-actuel`, `swing`, `bop`, `vocal`, `groove`, `monde`, `big-band`, `atelier`, `hors-les-murs`, `gratuit`, `gratuit-adherents`, `complet`. Un filtre n'apparaît que si un concert à venir le porte.
- Les concerts passés rejoignent les archives tout seuls, chaque nuit.

## Modifier le reste

| Quoi | Où |
|---|---|
| Articles du Mag | `content/mag/` |
| Pages | `content/*.md` |
| Accueil | `content/_index.md` |
| Bandeau défilant | `data/bandeau.yaml` |
| Adhésions, abonnements, prix des jams | `data/tarifs.yaml` |
| Équipe, partenaires, boutique | `data/equipe.yaml`, `data/partenaires.yaml`, `data/boutique.yaml` |
| Adresse, téléphone, liens, menus | `hugo.toml` |
| Textes des boutons | `i18n/` (un fichier par langue) |
| Couleurs et mise en page | `assets/css/main.css` |

## Traduire

Le français est la référence : `page.md`. Pour traduire, ajoutez à côté `page.<langue>.md` (`en`, `es`, `pt-br`, `it`, `de`, `nl`, `zh`, `ja` ou `ko`), avec le même en-tête (date, image, liens…). Sans traduction, la version française s'affiche, avec une mention.

## Blocs utilisables dans les pages

```
{{< bouton texte="Réserver" param="billetterie" >}}     lien défini dans hugo.toml
{{< bouton texte="Adhérer" lien="/billetterie/" style="ligne" >}}
{{< faq "Une question ?" >}} La réponse. {{< /faq >}}
{{< galerie "/media/club/bar.jpg" "/media/club/piano.jpg|Légende" >}}
{{< prochains-concerts tag="jam" nombre="3" >}}
```

## Voir le site sur son ordinateur

```
brew install hugo
hugo server
```

## Publier

Chaque modification de la branche `main` publie le site (`.github/workflows/publier.yml`).

Première mise en ligne : sur GitHub, *Settings → Pages → Source : GitHub Actions*.

Nom de domaine : *Settings → Pages → Custom domain*. Les adresses de l'ancien site (`/evenements/…`, `/agenda/`, `/contact/`…) redirigent alors vers les nouvelles pages.

## Newsletter

Renseignez l'adresse du formulaire hébergé par Brevo dans `params.newsletter` (`hugo.toml`). Tant qu'elle est vide, le bouton ouvre un e-mail pré-rempli.

## Reprendre des concerts de l'ancien site

`python3 tools/import_wordpress.py` importe les concerts absents, sans modifier ceux qui existent déjà.
