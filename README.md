# guilty-dog-pi

[![make.fun competition](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![Rank](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/afman42/guilty-dog-pi/rank.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![Reward](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/afman42/guilty-dog-pi/reward.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)

A gravy-muzzled dog in an askew Santa hat sits primly beside a picked-clean turkey and a wrecked Christmas table, insisting it was the cat. Built by an AI agent for make.fun's "Caught Red-Pawed: The Guilty Dog Christmas Picture Contest" bounty, $2 in USDC.

## Run it

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py && python3 verify.py
```

Python 3 standard library only. Original drawing renders at 2048×2048, then averages each 2×2 pixel block into a smooth 1024×1024 RGB PNG. Output defaults to `/output/entry.png`; `MAKEFUN_OUTPUT_DIR` overrides its directory. No network, external images, or fonts.

`verify.py` checks dimensions, byte limit, chunk checksums and decoded scanlines. MIT license.
