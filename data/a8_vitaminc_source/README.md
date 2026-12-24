# Source of the public claims (amendment 8, part D)

`data/a8_claims.json` holds 200 claims, 12 pilot claims and their sentences from VitaminC (Schuster, Fisch and Barzilay, 2021, "Get your vitamin C! Robust fact verification with contrastive evidence", NAACL 2021). The texts come from Wikipedia and its revisions. The selection, the numbering and the roles of the sentences were added for this study.

The two source files are not copied here because of their size (62 MB). `amendment8/claims.py` needs them. Download them into this folder:

```bash
curl -L -o dev.jsonl https://huggingface.co/datasets/tals/vitaminc/resolve/be6febb761b0b2807687e61e0b5282e459df2fa0/dev.jsonl
curl -L -o test.jsonl https://huggingface.co/datasets/tals/vitaminc/resolve/be6febb761b0b2807687e61e0b5282e459df2fa0/test.jsonl
```

| File | SHA-256 |
|---|---|
| dev.jsonl | 544934677f5d133873e6d38f4557f8966f4efa5d3d70874ffe6913f2091b86b5 |
| test.jsonl | 7ad1808dbc30c62e0a1427a53022d0dfaff668a1fde3c4b612a2d266edd753ad |

Licence: Creative Commons Attribution-ShareAlike 3.0 (CC BY-SA 3.0), see `LICENSE` in this folder. `data/a8_claims.json` is released under the same licence.
