# Evropská ruleta (LexonGames)

Grafická hra **Evropská ruleta** v Pythonu (`tkinter`) bez externích závislostí.

## Funkce
- Animované evropské kolo (37 čísel `0`–`36` v reálném pořadí) s kuličkou, stíny a odlesky
- Přehledné sázecí plátno se zvýrazněním pokrytých čísel při najetí myší
- 3D stojan na žetony (`10`, `25`, `50`, `100`, `500 Kč`) a stohy žetonů na stole
- Sázky: přímá čísla (`35:1`), řady a dvanáctky (`2:1`), rovné sázky (`1:1`)
- Ovládání: `Zpět`, `Vymazat`, `Zopakovat`, `2× Zdvojnásobit`, `+1 000 Kč` a historie posledních čísel

## Spuštění

```bash
python ruleta.py
```

## Testy

```bash
python -m unittest test_ruleta.py -v
```
