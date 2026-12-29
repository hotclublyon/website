---
title: "{{ replace (replaceRE `^\d{4}-\d{2}-\d{2}-` "" .File.ContentBaseName) "-" " " | title }}"
date: {{ with findRE `^\d{4}-\d{2}-\d{2}` .File.ContentBaseName }}{{ index . 0 }}{{ else }}{{ now.Format "2006-01-02" }}{{ end }}
heure: "20h30"
genre: ""
tags: []            # jam, jazz-actuel, swing, bop, vocal, groove, monde, big-band, atelier, hors-les-murs, gratuit, gratuit-adherents, complet
gamme: "Régulier"
tarif: "13 € / 16 € / 20 €"
billetterie: ""     # lien direct vers ce concert sur la billetterie
image: ""           # ex. /media/concerts/2027/nom-de-la-photo.jpg
musiciens:
  - "Prénom Nom : instrument"
infos:
  - "Place assise garantie jusqu’à 20h45"
video: ""
---

Présentation du concert.
