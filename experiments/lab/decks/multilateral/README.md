# Fishbone multilateral decks

Copied unchanged from https://github.com/ElyesAhmed/msw-models
(`multilateral/`, commit d1464ed). They are derived from SECTOR01_MSW1 and
SECTOR01X20_MSW2: same reservoir and water injector, but the producers are
replaced by 8 fishbone multisegment producers. Each has a horizontal mother
bore along J and three laterals along I. They are on oil-rate control
(3000 Sm3/day), with a 100 bar BHP limit.

| Alias | Deck | Grid | Wells / branches / segments / connections | Period |
|---|---|---|---|---|
| `ml8s2` | `SECTOR01_ML8_S2` | 15 x 25 x 134 | 8 / 32 / 128 / 209 | 24 months |
| `ml8s1` | `SECTOR01_ML8_S1` | 15 x 25 x 134 | 8 / 32 / 224 / 209 | 24 months |
| `x20ml8s2` | `SECTOR01X20_ML8_S2` | 15 x 500 x 134 (~280k cells) | 8 / 32 / 128 / 2964 | 24 months |
| `x20ml8s1` | `SECTOR01X20_ML8_S1` | 15 x 500 x 134 | 8 / 32 / 224 / 2964 | 24 months |
| `x20ml8s2_6m` | `SECTOR01X20_ML8_S2_6M` | 15 x 500 x 134 | as `_S2` | 6 months |
| `x20ml8bhp_1m` | `SECTOR01X20_ML8_BHP_1M` | 15 x 500 x 134 | as `_S2`, all producers on BHP from the start | 1 month |

S2 = two cells per segment, S1 = one. On the x20 grid the mother bore keeps
the same number of segments, so the x20 decks stress the number of connections
rather than the number of segments.

The decks include `../sector01/INCLUDE/*` and `../sector01x20/INCLUDE/*`.
`experiments/lab/decks/sector01` and `sector01x20` are relative symlinks to
`opm-tests/sector01{,x20}`, so opm-tests must sit next to opm-syssolver
(`~/Dev/opm-tests`). Those include files are identical to the msw-models copies
(checked with `diff -r`, Dec 2026). The generator (`make_multilateral.py`) and
the paper's solver configs stay in msw-models; do not regenerate the decks here.

Licence: derived from Equinor data, Open Database License (see the deck headers).
