#!/usr/bin/env python3
"""Lecture directe de l'index DILA du dépôt (lecture seule) : tous les articles d'un texte."""
import sqlite3, sys, textwrap
base, motif = sys.argv[1], sys.argv[2]
filtre = sys.argv[3] if len(sys.argv) > 3 else None
c = sqlite3.connect(f'file:/home/user/retraitecomptenotionelle/data/brut/dila/{base}.sqlite?mode=ro', uri=True)
for id_, date, fin, nature, num, titre, texte in c.execute(
        "select id, date, fin, nature, num, titre, texte from doc where titre like ? order by date, num", (f'%{motif}%',)):
    if filtre and filtre.lower() not in (texte or '').lower():
        continue
    print(f"## {id_}  {date} → {fin}  {nature}  art. {num}\n   {titre[:110]}")
    print(textwrap.fill(texte or '', 230, initial_indent='   ', subsequent_indent='   ')[:4500])
    print()
