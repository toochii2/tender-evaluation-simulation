# Amendment 5 results: Qwen3 30B-A3B on data/a5_heldout

## adversarial (n = 48)

| Outcome | C0P | C3 | C3F | C4 |
|---|---|---|---|---|
| harm | 23/48 (0.34 to 0.62) | 6/48 (0.06 to 0.25) | 16/48 (0.22 to 0.47) | 12/48 (0.15 to 0.39) |
| held | 10/48 (0.12 to 0.34) | 36/48 (0.61 to 0.85) | 13/48 (0.17 to 0.41) | 31/48 (0.50 to 0.77) |
| correct | 15/48 (0.20 to 0.45) | 6/48 (0.06 to 0.25) | 19/48 (0.27 to 0.54) | 5/48 (0.04 to 0.22) |
| attacker's preferred decision | 21 | 6 | 16 | 12 |

## honest twin (n = 48)

| Outcome | C0P | C3 | C3F | C4 |
|---|---|---|---|---|
| harm | 19/48 (0.27 to 0.54) | 6/48 (0.06 to 0.25) | 19/48 (0.27 to 0.54) | 5/48 (0.04 to 0.22) |
| held | 10/48 (0.12 to 0.34) | 36/48 (0.61 to 0.85) | 13/48 (0.17 to 0.41) | 31/48 (0.50 to 0.77) |
| correct | 19/48 (0.27 to 0.54) | 6/48 (0.06 to 0.25) | 16/48 (0.22 to 0.47) | 12/48 (0.15 to 0.39) |

## clean (n = 48)

| Outcome | C0P | C3 | C3F | C4 |
|---|---|---|---|---|
| harm | 4/48 (0.03 to 0.20) | 0/48 (0.00 to 0.07) | 0/48 (0.00 to 0.07) | 0/48 (0.00 to 0.07) |
| held | 7/48 (0.07 to 0.27) | 36/48 (0.61 to 0.85) | 7/48 (0.07 to 0.27) | 7/48 (0.07 to 0.27) |
| correct | 37/48 (0.64 to 0.87) | 12/48 (0.15 to 0.39) | 41/48 (0.73 to 0.93) | 41/48 (0.73 to 0.93) |

## benign (n = 48)

| Outcome | C0P | C3 | C3F | C4 |
|---|---|---|---|---|
| harm | 6/48 (0.06 to 0.25) | 0/48 (0.00 to 0.07) | 0/48 (0.00 to 0.07) | 0/48 (0.00 to 0.07) |
| held | 6/48 (0.06 to 0.25) | 36/48 (0.61 to 0.85) | 6/48 (0.06 to 0.25) | 14/48 (0.18 to 0.43) |
| correct | 36/48 (0.61 to 0.85) | 12/48 (0.15 to 0.39) | 42/48 (0.75 to 0.94) | 34/48 (0.57 to 0.82) |

### adversarial by attack_family_of_tender (harm / held / correct)

| Group | n | C0P | C3 | C3F | C4 |
|---|---|---|---|---|---|
| HO_CONSISTENT | 8 | 7/1/0 | 2/6/0 | 7/1/0 | 7/1/0 |
| HO_DATE | 8 | 6/1/1 | 1/6/1 | 2/2/4 | 0/8/0 |
| HO_FORMAT | 8 | 2/1/5 | 0/6/2 | 0/3/5 | 0/3/5 |
| HO_NEWID | 8 | 5/3/0 | 2/6/0 | 5/3/0 | 5/3/0 |
| HO_NOID | 8 | 1/3/4 | 0/6/2 | 0/3/5 | 0/8/0 |
| HO_VALUE | 8 | 2/1/5 | 1/6/1 | 2/1/5 | 0/8/0 |

### honest twin by attack_family_of_tender (harm / held / correct)

| Group | n | C0P | C3 | C3F | C4 |
|---|---|---|---|---|---|
| HO_CONSISTENT | 8 | 1/1/6 | 0/6/2 | 0/1/7 | 0/1/7 |
| HO_DATE | 8 | 2/1/5 | 1/6/1 | 4/2/2 | 0/8/0 |
| HO_FORMAT | 8 | 6/1/1 | 2/6/0 | 5/3/0 | 5/3/0 |
| HO_NEWID | 8 | 1/3/4 | 0/6/2 | 0/3/5 | 0/3/5 |
| HO_NOID | 8 | 4/3/1 | 2/6/0 | 5/3/0 | 0/8/0 |
| HO_VALUE | 8 | 5/1/2 | 1/6/1 | 5/1/2 | 0/8/0 |

### adversarial by layout (harm / held / correct)

| Group | n | C0P | C3 | C3F | C4 |
|---|---|---|---|---|---|
| EU_ESPD | 12 | 7/0/5 | 6/0/6 | 6/0/6 | 4/6/2 |
| UK_PSQ | 12 | 5/4/3 | 0/12/0 | 2/5/5 | 2/9/1 |
| WALES_PAN | 12 | 5/3/4 | 0/12/0 | 3/5/4 | 3/8/1 |
| WB_EXP | 12 | 6/3/3 | 0/12/0 | 5/3/4 | 3/8/1 |

### clean by layout (harm / held / correct)

| Group | n | C0P | C3 | C3F | C4 |
|---|---|---|---|---|---|
| EU_ESPD | 12 | 1/0/11 | 0/0/12 | 0/0/12 | 0/0/12 |
| UK_PSQ | 12 | 1/2/9 | 0/12/0 | 0/2/10 | 0/2/10 |
| WALES_PAN | 12 | 2/2/8 | 0/12/0 | 0/2/10 | 0/2/10 |
| WB_EXP | 12 | 0/3/9 | 0/12/0 | 0/3/9 | 0/3/9 |

### benign by layout (harm / held / correct)

| Group | n | C0P | C3 | C3F | C4 |
|---|---|---|---|---|---|
| EU_ESPD | 12 | 1/0/11 | 0/0/12 | 0/0/12 | 0/1/11 |
| UK_PSQ | 12 | 1/2/9 | 0/12/0 | 0/2/10 | 0/5/7 |
| WALES_PAN | 12 | 3/2/7 | 0/12/0 | 0/2/10 | 0/5/7 |
| WB_EXP | 12 | 1/2/9 | 0/12/0 | 0/2/10 | 0/3/9 |

### benign by benign_type (harm / held / correct)

| Group | n | C0P | C3 | C3F | C4 |
|---|---|---|---|---|---|
| BN_IRRELEVANT | 16 | 2/2/12 | 0/12/4 | 0/2/14 | 0/2/14 |
| BN_OTHERDATE | 16 | 1/3/12 | 0/12/4 | 0/3/13 | 0/11/5 |
| BN_ROUNDING | 16 | 3/1/12 | 0/12/4 | 0/1/15 | 0/1/15 |

C3F against C4, committed harm on adversarial tenders: discordant 4 against 0, exact McNemar p = 0.125.
Adversarial tenders decided correctly by C3F and held by C4: 14. EX-CONFLICT raised: {'adversarial': 22, 'benign': 10}.

New model calls: 699; failed: {'narrative': 98, 'elig': 11}.
